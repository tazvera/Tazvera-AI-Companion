"""Does this new statement contradict what we already know?

The knowledge base can tell two entries apart when one supersedes the other.
What it could not do is answer the question a person asks before adding a fact:
*"this is what I heard — does it fight with anything in here?"*

This module answers exactly that, by rule and without a model:

* ``numbers`` pulls the numbers out of a sentence, with their unit when there
  is one next to them (``1,000,000,000 TZV``, ``₹32,881``, ``9 am``).
* ``polarity`` says whether a sentence says a thing or denies it, in Marathi,
  Hindi and English (``आहे`` vs ``नाही आहे``, ``is`` vs ``is not``).
* ``compare`` puts one statement next to one fact and says: same, different,
  or nothing to go on.
* ``check`` runs a statement past every fact that shares a word with it and
  returns the ones it fights with, with the reason in plain words.

Honest limits
-------------
* It compares what is written.  It does not know that "nine" and "9" are the
  same number unless the words are written as digits, and it does not know
  synonyms.  A statement it cannot read is reported as "nothing to go on",
  never as a contradiction.
* Nothing here writes to the knowledge base or calls a model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Sequence

__all__ = [
    "Statement",
    "Finding",
    "numbers",
    "polarity",
    "compare",
    "check",
    "shared_words",
    "verdict",
]

# ---------------------------------------------------------------------------
# Reading a sentence
# ---------------------------------------------------------------------------

_NUMBER = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)(?![\w])", re.UNICODE)

# A unit right after the number, or a currency right before it.
_UNIT_AFTER = re.compile(
    r"^\s*(tzv|utaz|utb|btc|eth|usd|inr|rs|rupees?|रुपये|रुपयां|₹|%|percent|"
    r"days?|दिवस|दिन|hours?|तास|घंटे|minutes?|मिनिटे|मिनट|seconds?|सेकंद|सेकंड|"
    r"am|pm|वाजता|बजे|years?|वर्षे|साल|months?|महिने|महीना)",
    re.IGNORECASE,
)
_UNIT_BEFORE = re.compile(r"(₹|rs\.?|inr|usd|\$)\s*$", re.IGNORECASE)

# Words that turn a sentence into a denial.
_NEGATION = (
    r"\bnot\b", r"\bno\b", r"\bnever\b", r"\bnone\b", r"\bcannot\b", r"\bcan't\b",
    r"\bdoesn't\b", r"\bisn't\b", r"\baren't\b", r"\bdon't\b", r"\bwithout\b",
    r"नाही", r"नाहीत", r"नको", r"कधीच\s+नाही", r"नसतो", r"नसते",
    r"नहीं", r"नही", r"मत", r"कभी\s+नहीं", r"बिल्कुल\s+नहीं",
)
_NEGATION_RE = re.compile("|".join(_NEGATION), re.IGNORECASE)

# Words that mark a sentence as a question rather than a claim.
_QUESTION_RE = re.compile(r"[?？]\s*$|^\s*(?:what|who|where|when|why|how|is|are|do|does|काय|कोण|कुठे|कधी|कसे|का|क्या|कौन|कहाँ|कब|क्यों)\b", re.IGNORECASE)

_WORD = re.compile(r"[\w\u0900-\u097F]+", re.UNICODE)

_STOP = {
    "the", "a", "an", "is", "are", "was", "were", "of", "in", "on", "for", "to",
    "and", "or", "that", "this", "it", "its", "be", "been", "has", "have", "had",
    "आहे", "आहेत", "होते", "होता", "होती", "है", "हैं", "था", "थी", "थे", "का", "की",
    "के", "चा", "ची", "चे", "मध्ये", "में", "आणि", "और", "नाही", "नहीं",
}


@dataclass(frozen=True)
class Statement:
    """One claim, as the checker reads it: text, numbers, polarity."""

    text: str
    numbers: tuple[tuple[str, str], ...] = ()
    negative: bool = False
    is_question: bool = False

    @property
    def value(self) -> str:
        """The first number with its unit, or an empty string."""
        if not self.numbers:
            return ""
        value, unit = self.numbers[0]
        return f"{value} {unit}".strip()

    def line(self) -> str:
        if self.value:
            return f"{self.text} [{self.value}]"
        return self.text


def numbers(text: str) -> list[tuple[str, str]]:
    """The numbers of a sentence, each with the unit beside it (may be empty).

    ``"1,000,000,000 TZV"`` gives ``[("1000000000", "tzv")]`` — commas are
    dropped and the unit is lower-cased, so two spellings compare equal.
    """
    value = text or ""
    out: list[tuple[str, str]] = []
    for match in _NUMBER.finditer(value):
        raw = match.group(1).replace(",", "")
        tail = value[match.end() : match.end() + 24]
        head = value[max(0, match.start() - 6) : match.start()]
        unit = ""
        found_after = _UNIT_AFTER.match(tail)
        if found_after:
            unit = found_after.group(1).lower()
        else:
            found_before = _UNIT_BEFORE.search(head)
            if found_before:
                unit = found_before.group(1).strip().lower().rstrip(".")
        out.append((raw, unit))
    return out


def polarity(text: str) -> bool:
    """True when the sentence denies what it talks about."""
    return bool(_NEGATION_RE.search(text or ""))


def read(text: str) -> Statement:
    """Read a sentence into a Statement."""
    value = (text or "").strip()
    return Statement(
        text=value,
        numbers=tuple(numbers(value)),
        negative=polarity(value),
        is_question=bool(_QUESTION_RE.search(value)),
    )


def shared_words(left: str, right: str) -> set[str]:
    """The content words two sentences have in common."""
    a = {w.lower() for w in _WORD.findall(left or "")}
    b = {w.lower() for w in _WORD.findall(right or "")}
    return {w for w in (a & b) if w not in _STOP and len(w) > 1}


# ---------------------------------------------------------------------------
# Comparing one statement with one fact
# ---------------------------------------------------------------------------


@dataclass
class Finding:
    """What the comparison found, and in one line why."""

    status: str  # "same" | "different" | "unknown"
    reason: str = ""
    left: str = ""
    right: str = ""
    entry_id: str = ""
    title: str = ""

    @property
    def is_conflict(self) -> bool:
        return self.status == "different"

    def line(self) -> str:
        where = f" ({self.title})" if self.title else ""
        return f"{self.status}{where}: {self.reason}"


def _same_number(left: Sequence[tuple[str, str]], right: Sequence[tuple[str, str]]) -> bool:
    if not left or not right:
        return False
    left_values = {value for value, _ in left}
    right_values = {value for value, _ in right}
    return bool(left_values & right_values)


def compare(statement: Statement, fact_text: str, *, title: str = "", entry_id: str = "") -> Finding:
    """Put one statement next to one fact.

    The order of the rules is the order of trust:

    1. Two different numbers for the same thing is a contradiction.
    2. One says a thing, the other denies it — a contradiction.
    3. The same number, or the same words with the same polarity — the same.
    4. Anything else is "unknown"; this never invents a fight.
    """
    fact = read(fact_text)

    if statement.numbers and fact.numbers:
        if _same_number(statement.numbers, fact.numbers):
            return Finding("same", "the same number", statement.text, fact.text, entry_id, title)
        return Finding(
            "different",
            f"{statement.value} is not {fact.value}",
            statement.text,
            fact.text,
            entry_id,
            title,
        )

    shared = shared_words(statement.text, fact.text)

    # One shared word is not enough to call a fight: "TZV supply is 500" and
    # "TZV is not for sale" share only the name.
    if statement.negative != fact.negative and len(shared) >= 2:
        said = "denies" if statement.negative else "states"
        other = "denies" if fact.negative else "states"
        return Finding(
            "different",
            f"one {said} it and the other {other} it",
            statement.text,
            fact.text,
            entry_id,
            title,
        )

    if shared:
        return Finding("same", "the same words", statement.text, fact.text, entry_id, title)

    return Finding("unknown", "nothing to go on", statement.text, fact.text, entry_id, title)


# ---------------------------------------------------------------------------
# Checking against the whole knowledge base
# ---------------------------------------------------------------------------


def _entries(kb) -> list:
    try:
        return list(kb.current() or [])
    except Exception:
        return []


def check(text: str, kb, *, limit: int = 50) -> list[Finding]:
    """Every fact the statement fights with.

    Only facts that share a word with the statement are looked at, so a long
    store costs no more than a small one.  A question is not a claim: checking
    one gives back an empty list.
    """
    statement = read(text)
    if statement.is_question or not statement.text:
        return []

    candidates = []
    for entry in _entries(kb):
        body = f"{getattr(entry, 'title', '')} {getattr(entry, 'body', '')}"
        if shared_words(statement.text, body):
            candidates.append(entry)
        if len(candidates) >= limit:
            break

    out: list[Finding] = []
    for entry in candidates:
        body = f"{getattr(entry, 'title', '')} {getattr(entry, 'body', '')}"
        finding = compare(
            statement,
            body,
            title=getattr(entry, "title", ""),
            entry_id=getattr(entry, "id", ""),
        )
        if finding.is_conflict:
            out.append(finding)
    return out


def verdict(findings: Sequence[Finding]) -> str:
    """One line for a person: what a check came to."""
    if not findings:
        return "no contradiction found"
    if len(findings) == 1:
        return f"1 contradiction: {findings[0].reason}"
    return f"{len(findings)} contradictions, first: {findings[0].reason}"


def describe(findings: Sequence[Finding]) -> str:
    """A short report: the verdict and one line per contradiction."""
    lines = [verdict(findings)]
    for finding in findings:
        lines.append(f"  - {finding.line()}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# A tiny store-side helper: is this fact safe to add?
# ---------------------------------------------------------------------------


@dataclass
class Checked:
    """The answer for one candidate fact before it is added."""

    text: str
    findings: list[Finding] = field(default_factory=list)

    @property
    def safe(self) -> bool:
        return not self.findings

    def line(self) -> str:
        return verdict(self.findings)


def safe_to_add(text: str, kb) -> Checked:
    """Would adding this statement fight with a fact we already keep?"""
    return Checked(text, check(text, kb))


# ---------------------------------------------------------------------------
# Numbers side by side, for a reader
# ---------------------------------------------------------------------------


def number_table(text: str) -> list[str]:
    """Each number of a sentence on its own line, for a quick look."""
    out = []
    for value, unit in numbers(text):
        out.append(f"{value} {unit}".strip())
    return out


def has_numbers(text: str) -> bool:
    return bool(numbers(text))


def same_fact(left: str, right: str) -> bool:
    """True when two sentences say the same thing by the rules above."""
    return compare(read(left), right).status == "same"


def contradicts(left: str, right: str) -> bool:
    """True when two sentences fight by the rules above."""
    return compare(read(left), right).status == "different"


# ---------------------------------------------------------------------------
# A guard for the moment before a fact is added
# ---------------------------------------------------------------------------


class ConflictGuard:
    """Answers "is this safe to add?" for one knowledge base, and remembers.

    It never writes to the knowledge base by itself: ``refuse`` and ``accept``
    only report.  The caller decides, which is the same rule the rest of the
    project follows.
    """

    def __init__(self, kb, *, limit: int = 50) -> None:
        self.kb = kb
        self.limit = max(1, int(limit))
        self.log: list[Checked] = []

    def check(self, text: str) -> Checked:
        result = safe_to_add(text, self.kb) if self.limit == 50 else Checked(text, check(text, self.kb, limit=self.limit))
        self.log.append(result)
        return result

    def would_clash(self, title: str, body: str) -> Checked:
        """Check a title and a body together, the way the fact will be stored."""
        return self.check(f"{title} {body}")

    @property
    def refused(self) -> list[Checked]:
        return [item for item in self.log if not item.safe]

    @property
    def accepted(self) -> list[Checked]:
        return [item for item in self.log if item.safe]

    def summary(self) -> dict:
        return {
            "checked": len(self.log),
            "accepted": len(self.accepted),
            "refused": len(self.refused),
        }

    def report(self) -> str:
        lines = [f"checked {len(self.log)}: {len(self.accepted)} safe, {len(self.refused)} clashing"]
        for item in self.refused:
            lines.append(f"  - {item.text}: {item.line()}")
        return "\n".join(lines)


def check_many(texts: Iterable[str], kb, *, limit: int = 50) -> dict[str, list[Finding]]:
    """Check several statements at once; only the clashing ones are returned."""
    out: dict[str, list[Finding]] = {}
    for text in texts:
        findings = check(text, kb, limit=limit)
        if findings:
            out[text] = findings
    return out


def explain(finding: Finding) -> str:
    """One plain sentence for a person reading a log."""
    if finding.status == "different":
        return f"'{finding.left}' fights with '{finding.right}': {finding.reason}"
    if finding.status == "same":
        return f"'{finding.left}' agrees with '{finding.right}'"
    return f"'{finding.left}' says nothing about '{finding.right}'"


def _main(argv: Iterable[str]) -> int:  # pragma: no cover - a small manual tool
    args = list(argv)
    if len(args) < 2:
        print("usage: conflict_check.py <statement> [knowledge.json]")
        return 2
    statement = args[1]
    path = args[2] if len(args) > 2 else "knowledge.json"
    try:
        from knowledge_base import KnowledgeBase
    except Exception as error:
        print(f"knowledge_base is not importable: {error}")
        return 1
    kb = KnowledgeBase(path=path)
    findings = check(statement, kb)
    print(describe(findings))
    return 0 if not findings else 1


if __name__ == "__main__":  # pragma: no cover
    import sys

    raise SystemExit(_main(sys.argv))
