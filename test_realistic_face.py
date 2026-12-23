"""Task 2: the face has light and shade, not only an outline."""

import subprocess
from pathlib import Path

FACE_JS = Path(__file__).resolve().parent / "static" / "robot2050" / "robot_face.js"


def source() -> str:
    return FACE_JS.read_text(encoding="utf-8")


def test_the_face_has_warmth_and_shading():
    text = source()

    assert "warmth" in text
    assert "nose bridge" in text
    assert "chin and lower lip light" in text
    assert "cheeks" in text


def test_the_shading_stays_inside_the_face():
    text = source()

    assert "ctx.clip();" in text
    assert "ctx.restore();" in text


def test_the_drawing_code_parses():
    result = subprocess.run(["node", "--check", str(FACE_JS)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
