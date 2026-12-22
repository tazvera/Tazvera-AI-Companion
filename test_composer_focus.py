"""After sending, the box shrinks back and keeps the cursor."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_box_is_cleared_and_shrunk(tmp_path):
    text = page(tmp_path)

    assert "input.value = \"\";" in text
    assert "autoGrow();" in text


def test_the_cursor_stays_in_the_box(tmp_path):
    text = page(tmp_path)

    assert "input.focus();" in text


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
