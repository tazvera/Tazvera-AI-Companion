"""Enter sends the message; Shift+Enter starts a new line."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_enter_is_wired(tmp_path):
    text = page(tmp_path)

    assert 'addEventListener("keydown"' in text
    assert 'event.key !== "Enter"' in text


def test_shift_enter_is_left_alone(tmp_path):
    text = page(tmp_path)

    assert "event.shiftKey" in text


def test_it_presses_send_rather_than_sending_itself(tmp_path):
    text = page(tmp_path)

    assert 'getElementById("send").click()' in text


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
