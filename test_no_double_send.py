"""One press of Enter is one message, however long the key is held."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_a_held_key_does_not_repeat_the_message(tmp_path):
    assert "if (event.repeat) { return; }" in page(tmp_path)


def test_a_second_send_is_refused_while_one_is_in_flight(tmp_path):
    # The Enter key is refused while an answer is on its way; the button itself is
    # disabled, so it cannot be pressed twice. The form no longer refuses silently,
    # because a wedged Send must not stop the next message for ever.
    text = page(tmp_path)

    assert 'if (document.getElementById("send").disabled) { return; }' in text
    assert "send.disabled = true;" in text


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
