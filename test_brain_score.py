"""The brain may only get better on the yardstick, never quietly worse."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))

from brain_score import score  # noqa: E402

FLOOR = 165


def test_the_yardstick_has_not_slipped(monkeypatch):
    monkeypatch.setenv("KHATA_PATH", "unused.json")  # restored after the test

    right, total, missed = score()

    assert right >= FLOOR, f"{right}/{total}, missed: {missed}"
