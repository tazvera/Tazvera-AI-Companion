"""No panel behind the face, and one screen that does not scroll."""

from pathlib import Path

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

FACE = Path(__file__).resolve().parent / "static" / "robot2050" / "index.html"


def test_the_embedded_face_has_no_background():
    text = FACE.read_text(encoding="utf-8")

    assert "background: transparent !important;" in text
    assert "body.embedded #face" in text


def test_the_page_does_not_scroll_with_the_face_up(tmp_path):
    page = TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text

    assert "body.face-mode main { overflow: hidden; }" in page
