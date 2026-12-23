"""Task 1 of the hundred: a body, not only a floating face."""

import subprocess
from pathlib import Path

FACE_JS = Path(__file__).resolve().parent / "static" / "robot2050" / "robot_face.js"


def source() -> str:
    return FACE_JS.read_text(encoding="utf-8")


def test_a_body_is_drawn():
    text = source()

    assert "_drawBody" in text
    assert "shoulders and chest" in text


def test_it_has_two_hands():
    text = source()

    assert "two hands resting at the sides" in text
    assert "for (const side of [-1, 1])" in text


def test_it_moves_with_the_breath():
    text = source()

    assert "breathe" in text
    assert "sway" in text


def test_the_drawing_code_parses():
    result = subprocess.run(
        ["node", "--check", str(FACE_JS)], capture_output=True, text=True
    )

    assert result.returncode == 0, result.stderr
