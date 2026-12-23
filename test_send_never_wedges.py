"""A failed send must not leave the page unable to send again."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_box_empties_before_anything_can_throw(tmp_path):
    text = page(tmp_path)
    start = text.index('form.addEventListener("submit"')
    block = text[start : start + 900]

    assert block.index('input.value = "";') < block.index("bubble(text")


def test_the_cues_cannot_stop_the_send(tmp_path):
    text = page(tmp_path)

    assert 'try { faceListeningCue(); } catch (e) {}' in text
    assert 'try { startThinkingCue(); } catch (e) {}' in text


def test_a_previous_failure_does_not_block_the_next_message(tmp_path):
    text = page(tmp_path)

    assert 'if (send.disabled) return;   // one message at a time' not in text


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
