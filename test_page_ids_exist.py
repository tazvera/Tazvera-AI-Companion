"""Every element the page's script looks for must exist on the page.

A missing one does not fail loudly: the script throws at that line and every
handler after it is dead. That is how the face and menu buttons stopped working.
"""

import re

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_every_id_the_script_uses_exists(tmp_path):
    text = page(tmp_path)
    defined = set(re.findall(r'id="([^"]+)"', text))
    used = set(re.findall(r'getElementById\("([^"]+)"\)', text))

    missing = sorted(used - defined)
    assert missing == [], f"the script looks for elements that are not there: {missing}"


def test_the_error_line_exists(tmp_path):
    text = page(tmp_path)

    assert 'id="err"' in text
    assert ".err {" in text
