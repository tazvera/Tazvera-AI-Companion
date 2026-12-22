"""A stream that never starts must not leave Send dead."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_stream_can_be_aborted(tmp_path):
    text = page(tmp_path)

    assert "AbortController" in text
    assert "streamController.abort()" in text


def test_the_guard_is_a_minute(tmp_path):
    text = page(tmp_path)

    assert "60000" in text


def test_the_guard_is_cleared_on_both_ends(tmp_path):
    text = page(tmp_path)

    assert text.count("clearTimeout(streamGuard)") == 2


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
