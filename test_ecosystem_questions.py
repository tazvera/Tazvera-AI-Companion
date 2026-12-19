"""The questions the brain must be able to handle, before any answer exists.

These are questions, not facts: nothing here claims to know the answer. They
exist so the gaps are countable and the testing later is concrete.
"""

import json
from pathlib import Path

from ecosystem import TOPICS

QUESTIONS = Path(__file__).resolve().parent / "training" / "ecosystem_questions.jsonl"


def load() -> list[dict]:
    return [
        json.loads(line)
        for line in QUESTIONS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_every_question_has_a_known_topic():
    for row in load():
        assert row["topic"] in TOPICS, row


def test_all_three_languages_are_covered():
    assert {row["language"] for row in load()} == {"mr", "hi", "en"}


def test_every_topic_has_at_least_one_question():
    covered = {row["topic"] for row in load()}

    assert covered == set(TOPICS), f"missing: {set(TOPICS) - covered}"


def test_the_questions_are_questions():
    for row in load():
        assert row["question"].strip().endswith(("?", "।")), row
        assert len(row["question"]) > 10, row


def test_no_question_contains_an_answer_marker():
    """A file of questions must not smuggle in invented facts."""
    for row in load():
        assert "उत्तर:" not in row["question"]
        assert "Answer:" not in row["question"]
