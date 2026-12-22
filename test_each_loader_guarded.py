"""One failing drawer section must not empty the rest of the drawer."""

import re
import subprocess

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_each_loader_runs_in_its_own_guard(tmp_path):
    text = page(tmp_path)

    assert "].forEach(function (load) {" in text
    assert "try { load(); }" in text


def test_all_the_sections_are_still_called(tmp_path):
    text = page(tmp_path)
    start = text.index("].forEach(function (load) {")
    block = text[text.rindex("[", 0, start) : start]

    for name in ("loadMemories", "loadWallet", "loadAudit", "loadPairs", "loadNowStrip"):
        assert name in block, name


def test_the_script_still_parses(tmp_path):
    source = "\n".join(re.findall(r"<script>(.*?)</script>", page(tmp_path), re.S))
    path = tmp_path / "page.js"
    path.write_text(source, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
