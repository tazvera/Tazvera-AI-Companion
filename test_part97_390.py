"""Part 97: the page is usable at 390 pixels, and that is checked."""

import re

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def narrow_block(text: str) -> str:
    start = text.index("@media (max-width: 390px)")
    return text[start : text.index("}", text.index("#send", start)) + 1]


def test_the_narrow_rule_exists(tmp_path):
    assert "@media (max-width: 390px)" in page(tmp_path)


def test_the_page_cannot_scroll_sideways(tmp_path):
    block = narrow_block(page(tmp_path))

    assert "overflow-x: hidden" in block


def test_the_message_box_and_send_stay_on_the_first_screen(tmp_path):
    block = narrow_block(page(tmp_path))

    assert "#m {" in block
    assert "#send {" in block


def test_the_drawer_takes_the_whole_width(tmp_path):
    block = narrow_block(page(tmp_path))

    assert ".drawer {" in block
    assert "width: 100%" in block


def test_no_fixed_width_is_wider_than_the_phone(tmp_path):
    text = page(tmp_path)
    # Only fixed widths: "max-width: 640px" is a media query, not a box.
    widths = [
        int(value)
        for value in re.findall(r"(?<![-a-z])width:\s*(\d{3,4})px", text)
    ]

    assert all(value <= 390 for value in widths), widths
