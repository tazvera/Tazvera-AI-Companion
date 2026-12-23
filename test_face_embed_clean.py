"""Embedded, the face page shows the face and nothing else."""

from pathlib import Path

FACE = Path(__file__).resolve().parent / "static" / "robot2050" / "index.html"


def test_the_controls_are_hidden_when_embedded():
    text = FACE.read_text(encoding="utf-8")

    assert "body.embedded .row" in text
    assert "body.embedded button { display: none !important; }" in text
    assert "body.embedded .hint" in text


def test_it_does_not_scroll_when_embedded():
    text = FACE.read_text(encoding="utf-8")

    assert "body.embedded { overflow: hidden; }" in text


def test_the_card_has_no_frame_when_embedded():
    text = FACE.read_text(encoding="utf-8")

    assert "body.embedded .card { border: 0;" in text
