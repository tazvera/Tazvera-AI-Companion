"""The conversation the model is given survives a reload and a new tab."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_session_is_kept_in_local_storage(tmp_path):
    text = page(tmp_path)

    assert "window.localStorage.getItem(SESSION_KEY)" in text
    assert "window.localStorage.setItem(SESSION_KEY, fresh)" in text


def test_it_no_longer_resets_with_the_tab(tmp_path):
    text = page(tmp_path)

    assert "sessionStorage.getItem(SESSION_KEY)" not in text


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
