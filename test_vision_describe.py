"""Eyes that can describe, and refuse to invent when no model is installed."""

import base64

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from vision_describe import (
    OllamaVisionDescriber,
    SceneDescription,
    SceneDescriptionError,
    VisionModelUnavailableError,
)

FRAME = b"\xff\xd8\xff\xe0" + b"0" * 200


def api(**overrides) -> TestClient:
    settings = Settings(
        vision_enabled=True,
        vision_model=overrides.pop("vision_model", "llava"),
        knowledge_path="knowledge.json",
        **overrides,
    )
    return TestClient(create_app(settings))


def frame(**extra) -> dict:
    return {"frame_base64": base64.b64encode(FRAME).decode("ascii"), "camera_consent": True, **extra}


# --- the describer itself --------------------------------------------------


def test_an_empty_frame_is_refused():
    describer = OllamaVisionDescriber(model="llava")

    with pytest.raises(SceneDescriptionError):
        describer.describe(b"")


def test_a_frame_over_the_cap_is_refused():
    describer = OllamaVisionDescriber(model="llava", max_frame_bytes=10)

    with pytest.raises(SceneDescriptionError):
        describer.describe(b"x" * 50)


def test_a_remote_model_is_refused():
    with pytest.raises(SceneDescriptionError):
        OllamaVisionDescriber(model="llava", base_url="http://example.com:11434")


def test_a_missing_model_name_is_refused():
    with pytest.raises(VisionModelUnavailableError):
        OllamaVisionDescriber(model="")


def test_an_unreachable_model_says_so():
    describer = OllamaVisionDescriber(model="llava", base_url="http://127.0.0.1:9", timeout=0.5)

    with pytest.raises(VisionModelUnavailableError):
        describer.describe(FRAME)


def test_the_result_says_nothing_was_stored():
    assert SceneDescription(text="एक माणूस बसलेला आहे.", model="llava").stored is False


# --- through the API -------------------------------------------------------


def test_describe_needs_consent():
    response = api().post(
        "/vision/describe",
        json={"frame_base64": base64.b64encode(FRAME).decode("ascii"), "camera_consent": False},
    )

    assert response.status_code == 403


def test_describe_says_which_setting_is_missing_when_no_model():
    response = api(vision_model="").post("/vision/describe", json=frame())

    assert response.status_code == 503
    assert "VISION_MODEL" in response.json()["detail"]


def test_describe_is_off_when_vision_is_off():
    locked = TestClient(create_app(Settings(vision_enabled=False)))

    assert locked.post("/vision/describe", json=frame()).status_code == 503


def test_a_bad_frame_is_a_validation_error():
    response = api().post("/vision/describe", json={**frame(), "frame_base64": "not base64!"})

    assert response.status_code == 422


def test_an_unreachable_model_is_a_503_not_a_crash():
    response = TestClient(
        create_app(Settings(vision_enabled=True, vision_model="llava"))
    ).post("/vision/describe", json=frame())

    assert response.status_code == 503


# --- looking, then answering ----------------------------------------------


class FakeDescriber:
    name = "fake-vision"

    def __init__(self, text="एक माणूस टेबलासमोर बसलेला आहे."):
        self.text = text
        self.questions = []

    def describe(self, frame, question=""):
        self.questions.append(question)
        return SceneDescription(text=self.text, model="fake-vision")


class FakeBrain:
    name = "fake-brain"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        self.contexts.append(context)
        return "टेबलासमोर एक माणूस बसलेला दिसतो."


def test_the_description_reaches_the_answer():
    from vision_describe import answer_about_frame

    brain = FakeBrain()
    result = answer_about_frame(FakeDescriber(), brain, FRAME, "काय दिसतंय?")

    assert result["answered"] is True
    assert "बसलेला" in brain.contexts[0]
    assert result["stored"] is False


def test_without_a_model_only_the_description_comes_back():
    from vision_describe import answer_about_frame

    class NoBrain:
        name = "none"

    result = answer_about_frame(FakeDescriber(), NoBrain(), FRAME, "काय दिसतंय?")

    assert result["answered"] is False
    assert result["reply"] == ""
    assert result["description"]


def test_a_question_is_required():
    from vision_describe import answer_about_frame

    with pytest.raises(SceneDescriptionError):
        answer_about_frame(FakeDescriber(), FakeBrain(), FRAME, "   ")


def test_ask_needs_consent():
    response = api().post(
        "/vision/ask",
        json={
            "frame_base64": base64.b64encode(FRAME).decode("ascii"),
            "camera_consent": False,
            "question": "काय दिसतंय?",
        },
    )

    assert response.status_code == 403


def test_ask_without_a_vision_model_says_which_setting():
    response = api(vision_model="").post("/vision/ask", json={**frame(), "question": "काय दिसतंय?"})

    assert response.status_code == 503
    assert "VISION_MODEL" in response.json()["detail"]
