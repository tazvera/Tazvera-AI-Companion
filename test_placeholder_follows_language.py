"""The message box speaks the language that is chosen."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_there_is_a_placeholder_for_each_language(tmp_path):
    text = page(tmp_path)

    assert "तुमचा संदेश लिहा…" in text
    assert "अपना संदेश लिखें…" in text
    assert "Write your message…" in text


def test_the_placeholder_changes_with_the_choice(tmp_path):
    text = page(tmp_path)

    assert "function setPlaceholder" in text
    assert "box.placeholder = PLACEHOLDERS[chosen]" in text
    assert text.count("setPlaceholder();") == 2  # once at start, once on change


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
