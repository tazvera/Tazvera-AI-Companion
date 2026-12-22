"""Language and persona are remembered on the device."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_language_is_remembered(tmp_path):
    text = page(tmp_path)

    assert 'localStorage.getItem("tzv_lang")' in text
    assert 'localStorage.setItem("tzv_lang"' in text


def test_the_persona_is_remembered(tmp_path):
    text = page(tmp_path)

    assert 'localStorage.getItem("tzv_persona")' in text
    assert 'localStorage.setItem("tzv_persona"' in text


def test_a_private_window_does_not_break_the_page(tmp_path):
    text = page(tmp_path)

    assert "private mode" in text


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
