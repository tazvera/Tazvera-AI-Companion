"""Task 10: the page works on a phone as well as on a computer."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_face_gives_up_height_on_a_small_screen(tmp_path):
    text = page(tmp_path)

    assert "#faceWrap { flex: 0 0 30%; min-height: 140px;" in text
    assert "#faceWrap { flex: 0 0 26%; min-height: 120px; }" in text


def test_the_box_and_send_stay_on_screen(tmp_path):
    text = page(tmp_path)

    assert "#send { flex: 1 1 100%;" in text


def test_nothing_scrolls_sideways_on_a_phone(tmp_path):
    text = page(tmp_path)

    assert "overflow-x: hidden" in text
