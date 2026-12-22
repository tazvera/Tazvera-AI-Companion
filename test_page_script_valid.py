"""The page's JavaScript must parse, or every button on it is dead."""

import re
import subprocess

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def script(tmp_path) -> str:
    page = TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text
    return "\n".join(re.findall(r"<script>(.*?)</script>", page, re.S))


def test_the_script_parses(tmp_path):
    """A syntax error here kills every handler below it, silently."""
    source = script(tmp_path)
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")

    result = subprocess.run(
        ["node", "--check", str(path)], capture_output=True, text=True
    )
    if result.returncode != 0 and "not found" in (result.stderr or "").lower():
        pytest.skip("node is not installed here")

    assert result.returncode == 0, result.stderr


def test_the_stream_split_is_escaped(tmp_path):
    """The stream reader splits on a blank line; a real newline breaks the file."""
    source = script(tmp_path)

    assert 'split("\\n\\n")' in source
