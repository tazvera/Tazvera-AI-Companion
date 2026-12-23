"""The hundred-task list is tracked here, with an honest count."""

import re
from pathlib import Path

ROADMAP = Path(__file__).resolve().parent / "docs" / "ROADMAP-100.md"


def text() -> str:
    return ROADMAP.read_text(encoding="utf-8")


def test_all_hundred_tasks_are_listed():
    numbers = [int(n) for n in re.findall(r"^\| (\d+) \|", text(), re.M)]

    assert numbers == list(range(1, 101))


def test_every_task_has_a_status():
    for line in text().splitlines():
        if re.match(r"^\| \d+ \|", line):
            assert line.count("|") == 4, line


def test_the_counts_add_up():
    body = text()
    done = int(re.search(r"\*\*झालं: (\d+)\*\*", body).group(1))
    half = int(re.search(r"\*\*अर्धं: (\d+)\*\*", body).group(1))
    todo = int(re.search(r"\*\*बाकी: (\d+)\*\*", body).group(1))

    assert done + half + todo == 100
