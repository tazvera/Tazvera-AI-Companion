"""Part 9: fifty real Marathi questions, and the language each must be answered in."""

import json
from pathlib import Path

import pytest

from language_engine.detector import detect_universal_language

QUESTIONS = Path(__file__).resolve().parent / "training" / "marathi_questions.jsonl"


def load():
    return [json.loads(line) for line in QUESTIONS.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_there_are_fifty_and_they_are_all_marathi():
    rows = load()

    assert len(rows) >= 50
    assert {row["expected_language"] for row in rows} == {"mr"}


@pytest.mark.parametrize("row", load(), ids=lambda row: row["question"][:18])
def test_every_question_is_detected_as_marathi(row):
    seen = detect_universal_language(row["question"]).primary_language

    assert seen == row["expected_language"], row["question"]


def test_no_question_is_a_duplicate():
    texts = [row["question"] for row in load()]

    assert len(texts) == len(set(texts))
