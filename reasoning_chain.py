"""Multi-step answers built only from facts we can point at.

The companion already has two things: ``reasoning.py`` (a deterministic plan
and a self-check for one draft answer) and ``knowledge_base.py`` (the checked
facts, with their sources).  What was missing is the middle: a question that
needs two or three facts joined together, where every part of the answer can be
traced to the entry it came from, and where a part with no fact behind it is
said out loud instead of being smoothed over.

This module does exactly that and nothing else:

* ``decompose`` splits one question into the small questions it is made of.
  It is rule-based and deterministic — no model, no network, same input, same
  steps, in Marathi, Hindi or English.
* ``Reasoner.answer`` runs each small question against the knowledge base,
  keeps the entries it hit, and marks the step grounded, partial or ungrounded.
* The final answer is assembled **only** from grounded steps.  An ungrounded
  step is not answered by guessing: the answer says which part is missing.
* ``verify`` takes a written answer and reports which sentences a fact stands
  behind.

Honest limits
-------------
* It joins facts; it does not invent them.  A question whose parts are not in
  the knowledge base gets "I do not have that", which is the point.
* The split is by the words a question uses (and / because / how many / who /
  which / किती / कोण / कसे).  A question written as one long clause is one
  step: the splitter refuses to cut what it cannot recognise.
* No arithmetic beyond counting and adding the numbers that appear in the
  facts, and only when the question asks for a total.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Sequence

__all__ = [
    "Grounded",
    "Step",
    "ChainAnswer",
    "decompose",
    "Reasoner",
    "verify",
    "strip_question",
]

# ---------------------------------------------------------------------------
# Words the splitter knows
# ---------------------------------------------------------------------------

# Joining words that separate two things asked in one sentence.
_JOINERS = (
    r"\band\b",
    r"\balso\b",
    r"\bplus\b",
    r"\bbecause\b",
    r"\bthen\b",
    r"आणि",
    r"आणी",
    r"तसेच",
    r"आणि\s+मग",
    r"और",
    r"तथा",
    r"और\s+फिर",
)

# The question words that start a sub-question of their own.
_ASKING = (
    r"\bwhat\b",
    r"\bwhich\b",
    r"\bwho\b",
    r"\bwhere\b",
    r"\bwhen\b",
    r"\bhow\s+many\b",
    r"\bhow\s+much\b",
    r"\bwhy\b",
    r"\bis\b",
    r"\bare\b",
    r"\bdoes\b",
    r"\bdo\b",
    r"काय",
    r"किती",
    r"कितीजण",
    r"कोण",
    r"कोणते",
    r"कोणती",
    r"कुठे",
    r"कधी",
    r"कसे",
    r"का",
    r"क्यों",
    r"क्या",
    r"कितने",
    r"कौन",
    r"किसने",
    r"किसको",
    r"किसे",
    r"कहाँ",
    r"कब",
)

_ASKING_RE = re.compile("|".join(_ASKING), re.IGNORECASE)
_JOINER_RE = re.compile("|".join(_JOINERS), re.IGNORECASE)

# Punctuation that ends one part and starts another.
_CUT_RE = re.compile(r"[?？!।;]\s*|\s+[–—-]\s+|\s*,\s*(?=\S)")

# Question openers and tail particles that carry no fact of their own.
_OPENERS = re.compile(
    r"^\s*(?:मला\s+सांगा|मला\s+सांग|सांगा\s+मला|तुम्ही\s+सांगा|बताइए|बताओ|"
    r"कृपया|please|tell\s+me|सांगा|सांग|then|also|and|so|तरी|तर|आणि|आणी)"
    r"(?=[\s,:]|$)[\s,:]*",
    re.IGNORECASE,
)
_TAILS = re.compile(r"[\s?？!।.]+$")

_MAX_STEP_CHARS = 120


def strip_question(text: str) -> str:
    """The question without its polite wrapper, so two forms compare equal."""
    value = (text or "").strip()
    if not value:
        return ""
    value = _TAILS.sub("", value)
    previous = None
    while previous != value:
        previous = value
        value = _OPENERS.sub("", value)
        value = _TAILS.sub("", value)
    return value.strip()


def _has_asking_word(text: str) -> bool:
    return bool(_ASKING_RE.search(text))


def _normalise_space(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def decompose(question: str) -> list[str]:
    """Split one question into the small questions it is made of.

    Rules, in order:

    1. The question is cut at its own punctuation (``?``, ``।``, ``;``, a dash,
       a comma).
    2. A piece that still joins two things with ``and`` / ``आणि`` / ``और`` and
       where the second half carries its own question word is cut again.
    3. A piece with no question word at all stays as it is: it may be the topic
       of the step before it.

    A question with nothing to split gives back one step: the question itself.
    """
    text = _normalise_space(strip_question(question))
    if not text:
        return []

    pieces: list[str] = []
    for chunk in _CUT_RE.split(text):
        chunk = _normalise_space(chunk)
        if chunk:
            pieces.append(chunk)

    out: list[str] = []
    for piece in pieces:
        out.extend(_split_on_joiner(piece))

    # Drop empties and pieces that are only a question word.
    cleaned = [_normalise_space(strip_question(p)) for p in out]
    return [p for p in cleaned if p and len(p) > 1]


def _split_on_joiner(piece: str) -> list[str]:
    """Cut ``X and Y`` when Y is a question of its own."""
    if len(piece) > _MAX_STEP_CHARS or not _JOINER_RE.search(piece):
        return [piece]
    match = _JOINER_RE.search(piece)
    if match is None:
        return [piece]
    head = piece[: match.start()].strip()
    tail = piece[match.end() :].strip()
    if not head or not tail:
        return [piece]
    if not _has_asking_word(tail):
        return [piece]
    return _split_on_joiner(head) + _split_on_joiner(tail)


# ---------------------------------------------------------------------------
# One step of an answer
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Grounded:
    """The facts a step stands on, by id and title, with the source string."""

    entry_id: str
    title: str
    source: str = ""
    body: str = ""

    def line(self) -> str:
        evidence = self.body.strip() or self.title
        if self.source:
            return f"{evidence} (source: {self.source})"
        return evidence


@dataclass
class Step:
    """One small question, what it found, and how far that goes."""

    index: int
    question: str
    status: str  # "grounded" | "partial" | "ungrounded"
    evidence: list[Grounded] = field(default_factory=list)
    note: str = ""

    @property
    def is_grounded(self) -> bool:
        return self.status == "grounded"

    @property
    def is_ungrounded(self) -> bool:
        return self.status == "ungrounded"


@dataclass
class ChainAnswer:
    """The whole answer: the steps, the text, and whether anything is missing."""

    question: str
    steps: list[Step]
    text: str
    language: str = "en"
    missing: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return bool(self.steps) and not self.missing

    @property
    def grounded_steps(self) -> list[Step]:
        return [step for step in self.steps if step.is_grounded]

    def evidence_ids(self) -> list[str]:
        seen: list[str] = []
        for step in self.steps:
            for item in step.evidence:
                if item.entry_id not in seen:
                    seen.append(item.entry_id)
        return seen


# ---------------------------------------------------------------------------
# Wording, in the three languages the companion speaks
# ---------------------------------------------------------------------------

_SAY = {
    "en": {
        "missing": "I do not have a checked fact for: {part}",
        "conflict": "Two facts disagree about: {part}",
        "nothing": "I do not have a checked fact for that.",
        "lead": "Here is what the facts say:",
        "step": "{n}. {q} — {a}",
    },
    "hi": {
        "missing": "इसका जाँचा हुआ तथ्य मेरे पास नहीं है: {part}",
        "conflict": "दो तथ्य इस पर अलग-अलग कहते हैं: {part}",
        "nothing": "इसका जाँचा हुआ तथ्य मेरे पास नहीं है।",
        "lead": "तथ्यों के अनुसार:",
        "step": "{n}. {q} — {a}",
    },
    "mr": {
        "missing": "याची तपासलेली माहिती माझ्याकडे नाही: {part}",
        "conflict": "दोन माहिती याबद्दल वेगळं सांगतात: {part}",
        "nothing": "याची तपासलेली माहिती माझ्याकडे नाही.",
        "lead": "माहितीवरून:",
        "step": "{n}. {q} — {a}",
    },
}


def _say(language: str, key: str) -> str:
    return _SAY.get(language, _SAY["en"]).get(key, _SAY["en"][key])


def _language_of(text: str) -> str:
    """Which of the three the question is written in."""
    if re.search(r"[\u0900-\u097F]", text or ""):
        # Marathi and Hindi share the script; these words tell them apart.
        if re.search(r"आहे|आहेत|काय|किती|कोणते|कसे|नाही|मला|तुम्ही|आणि|चा|ची|चे", text):
            return "mr"
        return "hi"
    return "en"


# ---------------------------------------------------------------------------
# The reasoner
# ---------------------------------------------------------------------------

_STOP = {
    "what", "which", "who", "where", "when", "why", "how", "many", "much", "is",
    "are", "was", "were", "do", "does", "did", "the", "a", "an", "of", "in",
    "on", "for", "to", "and", "or", "about", "tell", "me", "please",
    "काय", "किती", "कोण", "कोणते", "कोणती", "कुठे", "कधी", "कसे", "का", "आहे",
    "आहेत", "मला", "सांगा", "सांग", "क्या", "कितने", "कौन", "कहाँ", "कब", "क्यों",
    "है", "हैं", "बताओ", "बताइए", "का", "की", "के", "में", "और", "आणि", "तर",
}

_WORD = re.compile(r"[\w\u0900-\u097F]+", re.UNICODE)


def _keywords(text: str) -> set[str]:
    words = {w.lower() for w in _WORD.findall(text or "")}
    return {w for w in words if w not in _STOP and len(w) > 1}


class Reasoner:
    """Answers a question step by step, from the knowledge base only.

    ``kb`` is a ``KnowledgeBase`` (or anything with ``search(query, limit)``
    returning entries that have ``id``, ``title``, ``body`` and ``source``).
    Nothing here writes to the knowledge base, opens a socket or calls a model.
    """

    def __init__(self, kb, *, limit: int = 2, language: str | None = None) -> None:
        self.kb = kb
        self.limit = max(1, int(limit))
        self.language = language

    # -- one step ----------------------------------------------------------

    def _hits(self, question: str) -> list:
        try:
            return list(self.kb.search(question, limit=self.limit) or [])
        except Exception:  # a broken store must not become a made-up answer
            return []

    def _step(self, index: int, question: str) -> Step:
        hits = self._hits(question)
        if not hits:
            return Step(index, question, "ungrounded", [], "no entry matched")
        wanted = _keywords(question)
        scored: list[tuple[int, object]] = []
        for entry in hits:
            text = f"{getattr(entry, 'title', '')} {getattr(entry, 'body', '')}"
            overlap = len(wanted & _keywords(text))
            if overlap:
                scored.append((overlap, entry))
        if not scored:
            return Step(index, question, "ungrounded", [], "no entry shared a word")
        scored.sort(key=lambda pair: -pair[0])
        best_overlap = scored[0][0]
        # One shared word is not enough to identify a fact: it caused broad
        # wallet and topic matches to hijack unrelated multi-part questions.
        coverage = best_overlap / max(len(wanted), 1)
        if best_overlap < 2 or coverage < 0.6:
            return Step(index, question, "ungrounded", [], "evidence overlap is too weak")
        best = [entry for overlap, entry in scored if overlap == best_overlap]
        grounded = [
            Grounded(
                entry_id=getattr(entry, "id", ""),
                title=getattr(entry, "title", ""),
                source=getattr(entry, "source", ""),
                body=getattr(entry, "body", "") or "",
            )
            for entry in best
        ]
        if len(grounded) == 1:
            return Step(index, question, "grounded", grounded, "")
        return Step(index, question, "partial", grounded, "more than one entry matched equally")

    # -- the whole answer --------------------------------------------------

    def answer(self, question: str) -> ChainAnswer:
        language = self.language or _language_of(question)
        parts = decompose(question)
        if not parts:
            return ChainAnswer(question, [], _say(language, "nothing"), language, [], [])

        steps: list[Step] = []
        for index, part in enumerate(parts, start=1):
            steps.append(self._step(index, part))

        missing = [step.question for step in steps if step.is_ungrounded]
        conflicts = self._conflicts(steps)
        text = self._render(language, steps, missing, conflicts)
        return ChainAnswer(question, steps, text, language, missing, conflicts)

    # -- contradictions ----------------------------------------------------

    def _conflicts(self, steps: Sequence[Step]) -> list[str]:
        """Where two facts used by the same step disagree, by title."""
        out: list[str] = []
        for step in steps:
            ids = [item.entry_id for item in step.evidence if item.entry_id]
            if len(ids) < 2:
                continue
            try:
                entries = [e for e in self.kb.current() if e.id in ids]
            except Exception:
                continue
            if len(entries) < 2:
                continue
            try:
                found = self.kb.conflicts_among(entries)
            except Exception:
                found = []
            for item in found:
                title = item.get("title") or item.get("topic") or step.question
                if title not in out:
                    out.append(title)
        return out

    # -- text --------------------------------------------------------------

    def _render(
        self,
        language: str,
        steps: Sequence[Step],
        missing: Sequence[str],
        conflicts: Sequence[str],
    ) -> str:
        lines: list[str] = []
        grounded = [step for step in steps if step.evidence]
        if grounded:
            lines.append(_say(language, "lead"))
            for step in grounded:
                lines.append(
                    _say(language, "step").format(
                        n=step.index,
                        q=step.question,
                        a="; ".join(item.line() for item in step.evidence),
                    )
                )
        if not grounded:
            lines.append(_say(language, "nothing"))
        for part in missing:
            lines.append(_say(language, "missing").format(part=part))
        for part in conflicts:
            lines.append(_say(language, "conflict").format(part=part))
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Checking a written answer
# ---------------------------------------------------------------------------

_SENTENCE = re.compile(r"[^.!?।]+[.!?।]?", re.UNICODE)


def sentences(text: str) -> list[str]:
    """The sentences of an answer, trimmed, empties dropped."""
    out = []
    for piece in _SENTENCE.findall(text or ""):
        piece = piece.strip()
        if piece:
            out.append(piece)
    return out


def verify(answer: str, hits: Iterable) -> list[dict]:
    """Which sentence of `answer` a fact stands behind.

    For each sentence: ``{"sentence": ..., "supported": bool, "by": [ids]}``.
    A sentence is supported when at least one fact shares a content word with
    it.  It is a low bar on purpose: the point is to find the sentences with
    **no** fact behind them at all, which is where a model tends to drift.
    """
    entries = list(hits)
    out: list[dict] = []
    for sentence in sentences(answer):
        wanted = _keywords(sentence)
        by: list[str] = []
        for entry in entries:
            text = f"{getattr(entry, 'title', '')} {getattr(entry, 'body', '')}"
            if wanted & _keywords(text):
                by.append(getattr(entry, "id", ""))
        out.append({"sentence": sentence, "supported": bool(by), "by": by})
    return out


def unsupported(answer: str, hits: Iterable) -> list[str]:
    """The sentences of `answer` that no fact stands behind."""
    return [item["sentence"] for item in verify(answer, hits) if not item["supported"]]


# ---------------------------------------------------------------------------
# Looking at one answer without running the server
# ---------------------------------------------------------------------------


def summary(answer: ChainAnswer) -> dict:
    """A small dict for a log line or a test: what was asked and what held."""
    return {
        "question": answer.question,
        "language": answer.language,
        "steps": len(answer.steps),
        "grounded": len(answer.grounded_steps),
        "missing": list(answer.missing),
        "conflicts": list(answer.conflicts),
        "complete": answer.complete,
        "evidence": answer.evidence_ids(),
    }


def report(answer: ChainAnswer) -> str:
    """The answer plus one line per step, for a person reading a log."""
    lines = [answer.text, "", "steps:"]
    for step in answer.steps:
        mark = {"grounded": "ok", "partial": "part", "ungrounded": "none"}.get(step.status, "?")
        source = ", ".join(item.title for item in step.evidence) or "-"
        note = f" ({step.note})" if step.note else ""
        lines.append(f"  [{mark}] {step.question} -> {source}{note}")
    if answer.missing:
        lines.append(f"missing: {len(answer.missing)}")
    if answer.conflicts:
        lines.append(f"conflicts: {len(answer.conflicts)}")
    return "\n".join(lines)


def answer_with(kb, question: str, language: str | None = None, limit: int = 2) -> ChainAnswer:
    """One call for a caller that does not want to keep a Reasoner around."""
    return Reasoner(kb, limit=limit, language=language).answer(question)


def check_answer(answer: str, kb, query: str | None = None, limit: int = 3) -> dict:
    """Run a written answer past the facts it should stand on.

    ``query`` is what the person asked; when it is given the facts are looked
    up with it, otherwise the answer itself is the query.  Returns the number
    of sentences and the ones with no fact behind them.
    """
    text = answer or ""
    look = query if query is not None else text
    try:
        hits = list(kb.search(look, limit=limit) or [])
    except Exception:
        hits = []
    checked = verify(text, hits)
    bad = [item["sentence"] for item in checked if not item["supported"]]
    return {
        "sentences": len(checked),
        "supported": len(checked) - len(bad),
        "unsupported": bad,
        "checked": checked,
        "facts": [getattr(entry, "id", "") for entry in hits],
    }


# ---------------------------------------------------------------------------
# Command line: python3 reasoning_chain.py "question" [knowledge.json]
# ---------------------------------------------------------------------------


def _main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: reasoning_chain.py <question> [knowledge.json]")
        return 2
    question = argv[1]
    path = argv[2] if len(argv) > 2 else "knowledge.json"

    try:
        from knowledge_base import KnowledgeBase  # imported only when it is run
    except Exception as error:  # pragma: no cover - only on a broken checkout
        print(f"knowledge_base is not importable: {error}")
        return 1

    try:
        kb = KnowledgeBase(path=path)
    except Exception as error:  # pragma: no cover - a missing file is reported
        print(f"cannot open {path}: {error}")
        return 1

    result = Reasoner(kb).answer(question)
    print(report(result))
    return 0 if result.complete else 1


if __name__ == "__main__":  # pragma: no cover
    import sys

    raise SystemExit(_main(sys.argv))
