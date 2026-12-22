"""The line under an answer stays short; the detail is on hover."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_only_two_facts_go_on_the_line(tmp_path):
    text = page(tmp_path)

    assert "meta.slice(0, 2)" in text


def test_the_rest_is_on_hover(tmp_path):
    text = page(tmp_path)

    assert "div.title = fullMeta" in text


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
