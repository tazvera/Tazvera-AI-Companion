"""Writing and talking are two screens; the face button opens the second."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_it_opens_on_the_writing_screen(tmp_path):
    text = page(tmp_path)

    assert "setFaceMode(wantsFace);" in text


def test_turning_it_off_is_still_remembered(tmp_path):
    text = page(tmp_path)

    assert 'localStorage.setItem(FACE_KEY, on ? "1" : "0")' in text


def test_the_eye_button_still_works(tmp_path):
    text = page(tmp_path)

    assert 'faceBtn.addEventListener("click"' in text


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
