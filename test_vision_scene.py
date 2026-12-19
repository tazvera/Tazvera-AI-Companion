"""The last description lives in memory for a minute and nowhere else."""

import base64

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from vision_scene import SceneCache, scene_status

FRAME = b"\xff\xd8\xff\xe0" + b"0" * 200


def api(**overrides) -> TestClient:
    return TestClient(
        create_app(
            Settings(
                vision_enabled=overrides.pop("vision_enabled", True),
                vision_model=overrides.pop("vision_model", ""),
                knowledge_path="knowledge.json",
                **overrides,
            )
        )
    )


def frame(**extra) -> dict:
    return {
        "frame_base64": base64.b64encode(FRAME).decode("ascii"),
        "camera_consent": True,
        **extra,
    }


# --- the cache -------------------------------------------------------------


def test_a_fresh_scene_comes_back():
    cache = SceneCache(ttl_seconds=60)
    cache.keep("टेबलावर एक कप आहे.", "llava", now=1000.0)

    scene = cache.get(now=1010.0)

    assert scene["text"] == "टेबलावर एक कप आहे."
    assert scene["age_seconds"] == 10.0
    assert scene["expires_in"] == 50.0


def test_an_old_scene_is_gone():
    cache = SceneCache(ttl_seconds=60)
    cache.keep("जुनी गोष्ट.", "llava", now=1000.0)

    assert cache.get(now=1100.0) is None
    assert cache.has_scene is False


def test_forgetting_is_immediate():
    cache = SceneCache()
    cache.keep("काहीतरी.", "llava")

    cache.forget()

    assert cache.get() is None


def test_nothing_was_ever_stored_on_disk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cache = SceneCache()
    cache.keep("फक्त स्मरणात.", "llava")

    assert list(tmp_path.iterdir()) == [], "the cache must not write anything"


# --- the status ------------------------------------------------------------


def test_status_names_every_missing_piece():
    class Off:
        vision_enabled = False
        vision_model = ""

    status = scene_status(Off(), backend_present=False)

    assert status["can_describe"] is False
    assert len(status["reasons"]) == 2
    assert any("VISION_ENABLED" in reason for reason in status["reasons"])
    assert any("VISION_MODEL" in reason for reason in status["reasons"])


def test_status_says_yes_only_when_both_are_true():
    class Ready:
        vision_enabled = True
        vision_model = "llava"

    assert scene_status(Ready(), backend_present=True)["can_describe"] is True


# --- through the API -------------------------------------------------------


def test_the_status_endpoint_explains_itself():
    body = api(vision_enabled=False, vision_model="").get("/vision/status").json()

    assert body["can_describe"] is False
    assert body["model"] is None
    assert len(body["reasons"]) == 2
    assert body["last_scene"] is None


def test_forget_says_nothing_was_stored():
    body = api().post("/vision/forget").json()

    assert body == {"forgotten": True, "stored": False}


def test_look_without_a_model_returns_the_cue_and_says_why():
    body = api(vision_model="").post("/vision/look", json=frame()).json()

    assert body["description"] is None
    assert "No vision model" in body["detail"]
    assert body["stored"] is False


def test_look_needs_consent():
    response = api().post(
        "/vision/look",
        json={"frame_base64": base64.b64encode(FRAME).decode("ascii"), "camera_consent": False},
    )

    assert response.status_code == 403


def test_an_oversized_frame_is_refused_before_the_model_is_called():
    response = api(vision_max_bytes=10).post("/vision/look", json=frame())

    assert response.status_code == 413
    assert "limit is 10" in response.json()["detail"]


def test_asking_about_a_scene_that_was_never_seen_is_a_409():
    response = api(vision_model="llava").post(
        "/vision/ask", json=frame(question="काय दिसतंय?", use_last_scene=True)
    )

    assert response.status_code == 409
