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

    # The hands now rest and gesture; the comment changed with the behaviour.
    assert "Two hands" in text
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


def test_the_hands_gesture_while_speaking():
    text = source()

    assert "const talking = Math.min(1, Math.max(0, d.mouth_open || 0))" in text
    assert "lift" in text and "gesture" in text


def test_the_head_drifts_and_the_body_leans():
    text = source()

    assert "idleYaw" in text and "idlePitch" in text
    assert "const lean = (d.head_yaw || 0) * w * 0.02;" in text
    assert "ctx.translate(sway + lean, breathe);" in text
