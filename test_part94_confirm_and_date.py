"""Part 94: a whole category asks first, and the report carries the day it ran."""

import re
from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

REPORT = Path(__file__).resolve().parent / "docs" / "TEST-REPORT.md"


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_forgetting_a_category_asks_first(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "window.confirm" in page
    assert "memories in " in page
    assert "if (!window.confirm(" in page


def test_the_confirmation_can_be_cancelled(tmp_path):
    page = client(tmp_path).get("/ui").text
    start = page.index("window.confirm")
    block = page[start : start + 400]

    assert "return;" in block, "cancelling must not delete"


def test_the_report_carries_a_valid_run_date():
    text = REPORT.read_text(encoding="utf-8")
    match = re.search(r"^- Run on: \*\*(\d{4}-\d{2}-\d{2})\*\*$", text, re.MULTILINE)

    assert match is not None
    assert date.fromisoformat(match.group(1)).isoformat() == match.group(1)


def test_the_report_has_no_old_date_left():
    text = REPORT.read_text(encoding="utf-8")

    assert not re.search(r"run on 2026-12-17", text)
