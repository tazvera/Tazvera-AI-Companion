"""The machine guide must match what the code actually reports."""

from pathlib import Path

GUIDE = Path(__file__).resolve().parent / "docs" / "MACHINE.md"


def test_the_guide_names_every_field_the_endpoint_returns():
    text = GUIDE.read_text(encoding="utf-8")

    for field in (
        "recommended_text_model",
        "vision_model_fits",
        "notes",
        "warnings",
        "suggested_env",
    ):
        assert field in text, f"{field} is returned but the guide does not name it"


def test_the_guide_names_the_two_holdbacks():
    text = GUIDE.read_text(encoding="utf-8")

    assert "3 GB of disk" in text
    assert "2 GB of memory" in text


def test_the_guide_says_what_still_works_on_a_small_machine():
    text = GUIDE.read_text(encoding="utf-8")

    assert "chat, memory, facts, events" in text
    assert "scene description and speech" in text
