"""How much of the chain question set the stored facts can actually answer.

This measures the knowledge, not the model: for each question it asks whether a
sourced fact exists that matches it. A question with no matching fact is a gap,
and saying so is more useful than a model answering it anyway.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class QuestionResult:
    topic: str
    language: str
    question: str
    answered: bool
    matched_title: str = ""


@dataclass
class KnowledgeReport:
    results: list[QuestionResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        by_topic: dict[str, dict[str, int]] = {}
        for result in self.results:
            bucket = by_topic.setdefault(result.topic, {"answered": 0, "missing": 0})
            bucket["answered" if result.answered else "missing"] += 1

        answered = sum(1 for r in self.results if r.answered)
        total = len(self.results)

        return {
            "total": total,
            "answered": answered,
            "missing": total - answered,
            "coverage_percent": round(100 * answered / total, 1) if total else 0.0,
            "by_topic": by_topic,
            "questions": [
                {
                    "topic": r.topic,
                    "language": r.language,
                    "question": r.question,
                    "answered": r.answered,
                    "matched_title": r.matched_title,
                }
                for r in self.results
            ],
        }


def load_questions(path: Path) -> list[dict]:
    if not Path(path).is_file():
        return []
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def run(questions, search) -> KnowledgeReport:
    """Ask the fact store about every question.

    `search` is the knowledge base's own search, so the answer here matches what
    the companion would actually be given at reply time.
    """
    report = KnowledgeReport()

    for row in questions:
        topic = row.get("topic", "")
        question = row.get("question", "")
        # Several candidates, not one: the companion is given a few facts in
        # context anyway, and a same-topic hit among them is an answer.
        hits = search(question, limit=10)

        matched = ""
        answered = False
        for hit in hits or []:
            title = getattr(hit, "title", "")
            # Only a fact filed under the same topic counts: a fee question
            # answered by a security note is not an answer.
            if title.split(":", 1)[0].strip() == topic:
                answered = True
                matched = title
                break

        report.results.append(
            QuestionResult(
                topic=topic,
                language=row.get("language", ""),
                question=question,
                answered=answered,
                matched_title=matched,
            )
        )

    return report
