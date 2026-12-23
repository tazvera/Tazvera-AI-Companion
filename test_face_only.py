"""The face stands alone: no card, no border, no scroll."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_no_border_around_the_face(tmp_path):
    text = page(tmp_path)
    start = text.index("#faceWrap .card {")
    rule = text[start : text.index("}", start)]

    assert "border: 0;" in rule
    assert "background: transparent;" in rule
    assert "border-radius: 0;" in rule


def test_nothing_scrolls_in_the_face(tmp_path):
    text = page(tmp_path)
    start = text.index("#faceFrame {")
    rule = text[start : text.index("}", start)]

    assert "overflow: hidden" in rule


def test_the_face_frame_has_no_panel(tmp_path):
    text = page(tmp_path)
    start = text.index("#faceFrame {")
    rule = text[start : text.index("}", start)]

    assert "background: transparent" in rule
