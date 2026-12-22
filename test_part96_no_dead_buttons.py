"""Part 96: no button on the page is decoration."""

import re

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def is_wired(page: str, button_id: str) -> bool:
    """A button is wired directly, or through a variable holding it."""
    direct = re.search(
        r'getElementById\("' + re.escape(button_id) + r'"\)\.addEventListener', page
    )
    if direct:
        return True

    holder = re.search(
        r'var\s+(\w+)\s*=\s*document\.getElementById\("' + re.escape(button_id) + r'"\)', page
    )
    if holder and re.search(re.escape(holder.group(1)) + r"\.addEventListener", page):
        return True

    # A submit button is wired through the form it belongs to.
    submit = re.search(
        r'<button[^>]*id="' + re.escape(button_id) + r'"[^>]*type="submit"', page
    )
    if submit and re.search(r'addEventListener\("submit"', page):
        return True

    return False


def test_every_button_does_something(tmp_path):
    text = page(tmp_path)
    ids = sorted(set(re.findall(r'<button[^>]*id="([^"]+)"', text)))

    assert ids, "the page should have buttons"
    dead = [button_id for button_id in ids if not is_wired(text, button_id)]
    assert dead == [], f"these buttons do nothing: {dead}"


def test_the_send_button_is_wired(tmp_path):
    text = page(tmp_path)

    assert is_wired(text, "send")


def test_the_face_toggle_is_wired(tmp_path):
    text = page(tmp_path)

    assert is_wired(text, "faceBtn")
