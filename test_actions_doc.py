"""The action guide must match the allowlist in the code."""

from pathlib import Path

from device_actions import ALLOWED_AVATAR_STATES, ALLOWED_PAGES

GUIDE = Path(__file__).resolve().parent / "docs" / "ACTIONS.md"


def test_every_allowed_page_is_in_the_guide():
    text = GUIDE.read_text(encoding="utf-8")

    for page in ALLOWED_PAGES:
        assert page in text, f"{page} is allowed but the guide does not say so"


def test_every_avatar_state_is_in_the_guide():
    text = GUIDE.read_text(encoding="utf-8")

    for state in ALLOWED_AVATAR_STATES:
        assert state in text, f"{state} is allowed but the guide does not say so"


def test_the_guide_lists_the_three_actions():
    text = GUIDE.read_text(encoding="utf-8")

    for action in ("open_page", "set_avatar_state", "say"):
        assert action in text


def test_the_guide_says_what_it_can_never_do():
    text = GUIDE.read_text(encoding="utf-8")

    assert "Write, move or delete a file" in text
    assert "Spend, sign or send anything" in text
    assert "Run twice" in text
