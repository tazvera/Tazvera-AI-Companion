"""The chain and wallet facts shipped with the project, and what they cover.

Every fact here came from the two repositories, with the file and commit in the
source field. Nothing was written from memory.
"""

import json
from pathlib import Path

from ecosystem import TOPICS, validate
from ecosystem_eval import load_questions, run
from knowledge_base import KnowledgeBase

FACTS = Path(__file__).resolve().parent / "training" / "ecosystem_facts.jsonl"
QUESTIONS = Path(__file__).resolve().parent / "training" / "ecosystem_questions.jsonl"


def facts() -> list[dict]:
    return [
        json.loads(line)
        for line in FACTS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_every_fact_is_valid():
    for row in facts():
        stored = validate(row)
        assert stored.topic in TOPICS


def test_every_topic_is_covered_by_the_shipped_facts():
    assert {row["topic"] for row in facts()} == set(TOPICS)


def test_every_fact_names_where_it_came_from():
    for row in facts():
        assert "tazvera/" in row["source"], row["title"]
        assert "@" in row["source"], "a commit id has to be in the source"


def test_no_fact_is_a_template_leftover():
    for row in facts():
        assert "EXAMPLE" not in row["source"]
        assert not row["title"].startswith("Example:")


def test_the_shipped_facts_answer_every_question(tmp_path):
    """The whole point: the 34 chain questions must have sourced answers."""
    store = KnowledgeBase(path=tmp_path / "knowledge.json")
    for row in facts():
        store.add(
            title=f"{row['topic']}: {row['title']}",
            body=row["body"],
            source=row["source"],
        )

    report = run(load_questions(QUESTIONS), store.search).to_dict()

    unanswered = [q["question"] for q in report["questions"] if not q["answered"]]
    assert report["total"] >= 30
    assert unanswered == [], f"no sourced answer for: {unanswered}"
