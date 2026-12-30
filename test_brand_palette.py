"""The page wears the brand: its colours and its fonts."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

PALETTE = ["#07130F", "#F2F7F3", "#D5E6DA", "#A8BDB0", "#65E6A0", "#F09A52", "#06100B", "#0D1D16"]


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_every_brand_colour_is_used(tmp_path):
    text = page(tmp_path).upper()

    for colour in PALETTE:
        assert colour in text, colour


def test_the_four_fonts_are_named(tmp_path):
    """Named, not downloaded: the page must not reach the internet for a font."""
    text = page(tmp_path)

    for family in ("Space Grotesk", "IBM Plex Mono", "Unbounded", "Mukta"):
        assert family in text, family
    assert "fonts.googleapis" not in text


def test_the_name_uses_the_display_face(tmp_path):
    text = page(tmp_path)

    assert "h1 { font-family: var(--font-name)" in text


def test_numbers_and_addresses_use_the_mono_face(tmp_path):
    text = page(tmp_path)

    assert "--font-mono: \"IBM Plex Mono\"" in text
