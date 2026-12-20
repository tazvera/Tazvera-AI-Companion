"""The wallet questions the shipped facts must be able to answer."""

import json
from pathlib import Path

from ecosystem_eval import load_questions, run
from knowledge_base import KnowledgeBase

FACTS = Path(__file__).resolve().parent / "training" / "ecosystem_facts.jsonl"
QUESTIONS = Path(__file__).resolve().parent / "training" / "wallet_questions.jsonl"


def test_the_wallet_question_set_exists_and_is_balanced():
    questions = load_questions(QUESTIONS)

    assert len(questions) >= 20
    assert {q["language"] for q in questions} == {"mr", "hi", "en"}


def test_the_shipped_facts_answer_every_wallet_question(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    for line in FACTS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        store.add(title=f"{row['topic']}: {row['title']}", body=row["body"], source=row["source"])

    report = run(load_questions(QUESTIONS), store.search).to_dict()

    unanswered = [q["question"] for q in report["questions"] if not q["answered"]]
    assert unanswered == [], f"no sourced answer for: {unanswered}"
