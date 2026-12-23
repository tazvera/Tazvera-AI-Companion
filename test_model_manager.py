"""Task 15: the page can say which models the machine has, and which one answers."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def api(tmp_path, **settings):
    return TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False, **settings)
        )
    )


def test_it_lists_what_is_installed(tmp_path):
    body = api(tmp_path).get("/models").json()

    assert "installed" in body
    assert isinstance(body["installed"], list)
    assert body["count"] == len(body["installed"])


def test_it_says_which_one_is_chosen(tmp_path):
    body = api(tmp_path, ai_model="qwen3.5:4b").get("/models").json()

    assert body["chosen"] == "qwen3.5:4b"


def test_it_never_downloads_anything(tmp_path):
    body = api(tmp_path).get("/models").json()

    assert body["downloads"] is False


def test_it_is_a_reviewed_route():
    from route_map import REVIEWED

    assert ("/models", "GET") in REVIEWED
