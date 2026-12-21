"""Part 50: the checks are measured over the whole question set."""

import json
from pathlib import Path

from check_report import load_all_questions, measure
from knowledge_base import KnowledgeBase

FACTS = Path(__file__).resolve().parent / "training" / "ecosystem_facts.jsonl"


def shipped_store(tmp_path) -> KnowledgeBase:
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    for line in FACTS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        store.add(
            title=f"{row['topic']}: {row['title']}",
            body=row["body"],
            source=row["source"],
            origin="shipped",
        )
    return store


def test_all_hundred_questions_are_measured(tmp_path):
    report = measure(shipped_store(tmp_path), lambda question, language: "ठीक आहे, समजलं.")

    assert report["questions"] == 100
    assert report["with_facts"] >= 90, "most questions should find a fact"


def test_the_report_says_what_it_measured(tmp_path):
    report = measure(shipped_store(tmp_path), lambda question, language: "ठीक आहे.")

    assert "placeholder answers" in report["note"]
    assert isinstance(report["checks"], dict)


def test_a_bad_answer_shows_up_in_the_counts(tmp_path):
    report = measure(
        shipped_store(tmp_path), lambda question, language: "फी चेनवर ठरते आणि बदलते " * 6
    )

    assert report["checks"].get("repetition", 0) >= 1
