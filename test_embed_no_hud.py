"""Embedded, the face carries no caption and the page carries no label."""

import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

FACE_JS = Path(__file__).resolve().parent / "static" / "robot2050" / "robot_face.js"


def test_the_canvas_caption_is_off_when_embedded():
    text = FACE_JS.read_text(encoding="utf-8")

    # The zip detects embed mode once and guards the caption with it.
    assert "this.embed = !!(" in text
    assert "if (!this.embed) {" in text


def test_the_page_has_no_visor_label(tmp_path):
    page = TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text

    assert "Tazvera Visor</span>" not in page


def test_the_drawing_code_parses():
    result = subprocess.run(["node", "--check", str(FACE_JS)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
