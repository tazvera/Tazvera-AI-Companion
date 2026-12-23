"""Embedded, the face has no panel of its own behind it."""

from pathlib import Path

FACE = Path(__file__).resolve().parent / "static" / "face" / "index.html"


def text() -> str:
    return FACE.read_text(encoding="utf-8")


def test_the_background_is_transparent_when_embedded():
    assert "html.embedded,body.embedded{background:transparent!important}" in text()


def test_the_page_marks_itself_when_embedded():
    assert "classList.add('embedded')" in text()


def test_the_loading_text_is_hidden_when_embedded():
    assert "body.embedded #mouth{display:none}" in text()
