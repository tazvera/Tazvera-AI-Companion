"""How often each self-check fires over the question set we ship.

This runs the checks against the answers the app gives *without a model* — the
placeholder replies. That is not a measure of a model's quality; it is a measure
of what a person sees on a machine with nothing installed, which is the honest
thing to report when there is no model to test.
"""

from collections import Counter
from pathlib import Path

import checks_log
from ecosystem_eval import load_questions
from knowledge_base import KnowledgeBase
from reasoning import ReasoningEngine

QUESTIONS = Path(__file__).resolve().parent / "training"


def load_all_questions():
    questions = []
    for name in ("ecosystem_questions.jsonl", "wallet_questions.jsonl"):
        questions.extend(load_questions(QUESTIONS / name))
    return questions


def measure(store: KnowledgeBase, answer_for, engine: ReasoningEngine | None = None) -> dict:
    engine = engine or ReasoningEngine()
    counts: Counter[str] = Counter()
    answered_from_facts = 0

    for question in load_all_questions():
        text = question["question"]
        language = question["language"]
        facts = store.as_context(text, limit=3)
        if facts:
            answered_from_facts += 1
        answer = answer_for(text, language)
        for issue in engine.self_check(text, answer, language, given_facts=facts).issues:
            counts[checks_log.kind(issue)] += 1

    return {
        "questions": len(load_all_questions()),
        "with_facts": answered_from_facts,
        "checks": dict(counts),
        "note": (
            "Measured on the placeholder answers the app gives with no model "
            "installed, not on a model's answers."
        ),
    }


def main() -> None:
    from config import load_settings
    from main import PLACEHOLDER_REPLIES

    settings = load_settings()
    store = KnowledgeBase(path=settings.knowledge_path)
    report = measure(store, lambda question, language: PLACEHOLDER_REPLIES.get(language, ""))
    print(f"questions: {report['questions']}")
    print(f"answered from facts: {report['with_facts']}")
    for kind, count in sorted(report["checks"].items()):
        print(f"  {kind}: {count}")
    print(report["note"])


if __name__ == "__main__":
    main()
