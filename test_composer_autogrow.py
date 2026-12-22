"""The message box grows while a long message is written."""

import re

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_growth_function_exists(tmp_path):
    text = page(tmp_path)

    assert "function autoGrow" in text
    assert "scrollHeight" in text


def test_it_is_wired_to_typing(tmp_path):
    text = page(tmp_path)

    assert 'getElementById("m").addEventListener("input", autoGrow)' in text


def test_it_stops_at_the_ceiling(tmp_path):
    text = page(tmp_path)

    assert "window.innerHeight * 0.4" in text


def test_the_script_still_parses(tmp_path):
    import subprocess

    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
