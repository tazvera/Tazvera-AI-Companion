"""Task 6: the face shows something while it speaks."""

import subprocess
from pathlib import Path

FACE_JS = Path(__file__).resolve().parent / "static" / "robot2050" / "robot_face.js"


def source() -> str:
    return FACE_JS.read_text(encoding="utf-8")


def test_the_brows_lift_while_speaking():
    text = source()

    assert "const speaking = clamp(d.mouth_open, 0, 1);" in text
    assert "d.brow_raise + speaking * 0.35" in text


def test_it_settles_back_when_the_answer_ends():
    # The lift is proportional to the mouth, so it returns to rest at zero.
    assert "speaking * 0.35" in source()


def test_the_drawing_code_parses():
    result = subprocess.run(["node", "--check", str(FACE_JS)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
