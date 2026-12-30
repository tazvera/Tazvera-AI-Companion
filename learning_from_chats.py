"""Learning from a chat — with the person's yes as the gate.

The companion does not learn today: a fact the person tells it in a chat is
gone as soon as the conversation moves on.  This module is the missing step,
kept deliberately small and boring:

1. ``extract`` reads one message and pulls out the sentences the person wrote
   as a fact about themselves or the project (``remember that ...``,
   ``माझं नाव ... आहे``, ``X म्हणजे Y`` and the same in Hindi).
2. ``Learner.offer`` stores those as **pending candidates**.  Nothing is added
   to the knowledge base here.
3. Only ``Learner.approve`` writes a candidate into the knowledge base, with
   the source recorded as what the person said.  ``reject`` keeps it out and
   remembers why.

Honest limits
-------------
* The extraction is rule-based and deterministic; it is not a model and it does
  not guess.  A sentence with no clear marker stays out.
* Nothing here is called from ``main.py`` yet: this is the piece, not the wire.
* A candidate never becomes a fact by itself — an unanswered candidate simply
  stays pending.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence

__all__ = [
    "Candidate",
    "PendingStore",
    "Learner",
    "extract",
    "language_of",
    "normalise",
    "source_line",
]

# ---------------------------------------------------------------------------
# What a person writes when they mean "keep this"
# ---------------------------------------------------------------------------

# Openers that mark the rest of the sentence as a fact to keep.
_REMEMBER = re.compile(
    r"^\s*(?:remember(?:\s+that)?|note\s+that|keep\s+in\s+mind(?:\s+that)?|"
    r"लक्षात\s+ठेवा(?:\s+की)?|आठवणीत\s+ठेवा|आठवात\s+ठेवा|याद\s+रखो(?:\s+कि)?|"
    r"याद\s+रखिए|नोट\s+करो)(?=[\s:,-]|$)[\s:,-]*",
    re.IGNORECASE,
)

# "my name is X" / "माझं नाव X आहे" / "मेरा नाम X है"
_NAME = re.compile(
    r"(?:my\s+name\s+is|माझ[ंा]\s+नाव|माझे\s+नाव|मेरा\s+नाम|मेरा\s+नाम\s+है|मेरा\s+नाम)\s*[:\-]?\s*"
    r"(?P<name>[^.!?।\n]{1,60}?)\s*(?:आहे|आहेत|है|हैं)?\s*[.!?।]?\s*$",
    re.IGNORECASE,
)

# "X means Y" / "X म्हणजे Y" / "X का मतलब Y है"
_MEANS = re.compile(
    r"^\s*(?P<term>[^.!?।\n]{1,60}?)\s*(?:means|म्हणजे|म्हणजेच|का\s+मतलब|का\s+अर्थ)\s*"
    r"(?P<meaning>[^.!?।\n]{1,200}?)\s*(?:आहे|आहेत|है|हैं)?\s*[.!?।]?\s*$",
    re.IGNORECASE,
)

# "X is Y" / "X आहे Y" is far too broad to trust; only the marked forms above
# are taken, and this module says so rather than pretending otherwise.

_SENTENCE_SPLIT = re.compile(r"[.!?।\n]+", re.UNICODE)
_SPACE = re.compile(r"\s+")

# A candidate this long is a paragraph, not a fact.
MAX_BODY = 400
MAX_TITLE = 120

_MARATHI_WORDS = re.compile(r"आहे|आहेत|काय|किती|कोणते|कसे|नाही|मला|तुम्ही|आणि|माझ|आम्ह|तुझ|म्हणजे|लक्षात|ठेवा|आठव|नाव|वाजता|उघडतं")
_HINDI_WORDS = re.compile(r"क्या|कितना|कितनी|कौन|कैसे|नहीं|मुझे|आपको|और|मेरा|मेरी|हमारा|है|हैं|याद|रखो|नाम")


def language_of(text: str) -> str:
    """'mr', 'hi' or 'en' — the same three the companion speaks.

    Marathi and Hindi share the script, so the words decide: whichever list
    matches more of them wins, and a tie falls to Hindi, which is the more
    common of the two for a short sentence.
    """
    value = text or ""
    if not re.search(r"[\u0900-\u097F]", value):
        return "en"
    marathi = len(_MARATHI_WORDS.findall(value))
    hindi = len(_HINDI_WORDS.findall(value))
    if marathi > hindi:
        return "mr"
    return "hi"


def normalise(text: str) -> str:
    """A comparison form: spaces collapsed, case folded, ends trimmed."""
    return _SPACE.sub(" ", (text or "").strip()).casefold()


def source_line(language: str) -> str:
    """What the source field says when the fact came from the person."""
    if language == "mr":
        return "तुम्ही सांगितलं"
    if language == "hi":
        return "आपने बताया"
    return "you told me"


# ---------------------------------------------------------------------------
# A candidate fact
# ---------------------------------------------------------------------------


@dataclass
class Candidate:
    """One fact the person offered, waiting for a yes or a no."""

    title: str
    body: str
    language: str = "en"
    message: str = ""
    status: str = "pending"  # "pending" | "approved" | "rejected"
    note: str = ""
    id: str = ""
    created_at: str = ""
    entry_id: str = ""

    def __post_init__(self) -> None:
        self.title = _SPACE.sub(" ", (self.title or "").strip())[:MAX_TITLE]
        self.body = _SPACE.sub(" ", (self.body or "").strip())[:MAX_BODY]
        if not self.id:
            self.id = self._make_id()
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()

    def _make_id(self) -> str:
        raw = f"{normalise(self.title)}|{normalise(self.body)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]

    @property
    def is_pending(self) -> bool:
        return self.status == "pending"

    @property
    def is_approved(self) -> bool:
        return self.status == "approved"

    @property
    def key(self) -> tuple[str, str]:
        return (normalise(self.title), normalise(self.body))

    def line(self) -> str:
        return f"{self.title}: {self.body} [{self.status}]"

    def as_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# Reading a message
# ---------------------------------------------------------------------------


def extract(message: str, *, language: str | None = None) -> list[Candidate]:
    """The facts a message offers, by rule.  Nothing is stored here."""
    text = (message or "").strip()
    if not text:
        return []
    lang = language or language_of(text)
    out: list[Candidate] = []
    seen: set[tuple[str, str]] = set()

    for sentence in _SENTENCE_SPLIT.split(text):
        sentence = _SPACE.sub(" ", sentence).strip()
        if len(sentence) < 4:
            continue
        for candidate in _from_sentence(sentence, text, lang):
            if candidate.key in seen:
                continue
            seen.add(candidate.key)
            out.append(candidate)
    return out


def _from_sentence(sentence: str, whole: str, language: str) -> list[Candidate]:
    found: list[Candidate] = []

    match = _REMEMBER.match(sentence)
    if match:
        rest = sentence[match.end() :].strip(" :,-")
        if rest:
            found.append(
                Candidate(
                    title=_title_from(rest, language),
                    body=rest,
                    language=language,
                    message=whole[:1000],
                )
            )
        return found

    match = _NAME.search(sentence)
    if match:
        name = match.group("name").strip(" .!?।")
        if name and len(name) <= 60:
            title = {"mr": "नाव", "hi": "नाम"}.get(language, "Name")
            found.append(
                Candidate(
                    title=title,
                    body=name,
                    language=language,
                    message=whole[:1000],
                )
            )
        return found

    match = _MEANS.search(sentence)
    if match:
        term = match.group("term").strip()
        meaning = match.group("meaning").strip()
        if term and meaning and len(term) <= 60:
            found.append(
                Candidate(
                    title=term,
                    body=f"{term} — {meaning}",
                    language=language,
                    message=whole[:1000],
                )
            )
    return found


def _title_from(rest: str, language: str) -> str:
    """A short title from the sentence: its first few words."""
    words = rest.split()
    if len(words) <= 6:
        return rest[:MAX_TITLE]
    return " ".join(words[:6])[:MAX_TITLE]


# ---------------------------------------------------------------------------
# The pending list on disk
# ---------------------------------------------------------------------------


class PendingStore:
    """Candidates kept in one JSON file next to the knowledge base.

    The file is plain JSON so it can be read, copied and deleted by hand.  A
    missing file is an empty list; a broken file raises, it is never guessed at.
    """

    def __init__(self, path: Path | str = "pending_facts.json") -> None:
        self.path = Path(path)
        self._items: list[Candidate] = []
        self._load()

    # -- disk --------------------------------------------------------------

    def _load(self) -> None:
        if not self.path.exists():
            self._items = []
            return
        raw = json.loads(self.path.read_text(encoding="utf-8") or "[]")
        if isinstance(raw, dict):
            raw = raw.get("candidates", [])
        items = []
        for row in raw:
            if not isinstance(row, dict):
                continue
            items.append(
                Candidate(
                    title=row.get("title", ""),
                    body=row.get("body", ""),
                    language=row.get("language", "en"),
                    message=row.get("message", ""),
                    status=row.get("status", "pending"),
                    note=row.get("note", ""),
                    id=row.get("id", ""),
                    created_at=row.get("created_at", ""),
                    entry_id=row.get("entry_id", ""),
                )
            )
        self._items = items

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps([item.as_dict() for item in self._items], ensure_ascii=False, indent=1),
            encoding="utf-8",
        )

    # -- reading -----------------------------------------------------------

    def __len__(self) -> int:
        return len(self._items)

    def all(self) -> list[Candidate]:
        return list(self._items)

    def pending(self) -> list[Candidate]:
        return [item for item in self._items if item.is_pending]

    def approved(self) -> list[Candidate]:
        return [item for item in self._items if item.is_approved]

    def rejected(self) -> list[Candidate]:
        return [item for item in self._items if item.status == "rejected"]

    def get(self, candidate_id: str) -> Candidate | None:
        for item in self._items:
            if item.id == candidate_id:
                return item
        return None

    def find(self, title: str, body: str) -> Candidate | None:
        key = (normalise(title), normalise(body))
        for item in self._items:
            if item.key == key:
                return item
        return None

    def counts(self) -> dict:
        return {
            "pending": len(self.pending()),
            "approved": len(self.approved()),
            "rejected": len(self.rejected()),
            "total": len(self._items),
        }

    # -- writing -----------------------------------------------------------

    def add(self, candidate: Candidate) -> Candidate:
        """Add a candidate, or give back the one already there."""
        existing = self.find(candidate.title, candidate.body)
        if existing is not None:
            return existing
        self._items.append(candidate)
        self.save()
        return candidate

    def set_status(self, candidate_id: str, status: str, note: str = "", entry_id: str = "") -> Candidate | None:
        item = self.get(candidate_id)
        if item is None:
            return None
        item.status = status
        if note:
            item.note = note
        if entry_id:
            item.entry_id = entry_id
        self.save()
        return item

    def forget(self, candidate_id: str) -> bool:
        """Drop a candidate for good.  Used when the person says 'not this'."""
        for index, item in enumerate(self._items):
            if item.id == candidate_id:
                del self._items[index]
                self.save()
                return True
        return False


# ---------------------------------------------------------------------------
# The learner
# ---------------------------------------------------------------------------


class Learner:
    """Offers candidates from a message and applies the person's answer.

    ``kb`` is a ``KnowledgeBase`` (anything with ``add(title, body, source,
    language, origin)``).  Nothing is written to it until ``approve`` is called.
    """

    def __init__(self, store: PendingStore, kb=None) -> None:
        self.store = store
        self.kb = kb

    # -- offering ----------------------------------------------------------

    def offer(self, message: str, *, language: str | None = None) -> list[Candidate]:
        """Read a message, keep what it offers as pending, return them."""
        fresh: list[Candidate] = []
        for candidate in extract(message, language=language):
            stored = self.store.add(candidate)
            fresh.append(stored)
        return fresh

    def offer_many(self, messages: Iterable[str], *, language: str | None = None) -> list[Candidate]:
        """Offer every message of a conversation; the same rules, one pass."""
        stored: list[Candidate] = []
        for candidate in extract_many(messages, language=language):
            stored.append(self.store.add(candidate))
        return stored

    # -- deciding ----------------------------------------------------------

    def approve(self, candidate_id: str) -> Candidate | None:
        """Write one pending candidate into the knowledge base."""
        item = self.store.get(candidate_id)
        if item is None:
            return None
        if item.status == "approved":
            return item
        if self.kb is None:
            raise ValueError("no knowledge base to write into")
        entry = self.kb.add(
            item.title,
            item.body,
            source=source_line(item.language),
            language=item.language,
            origin="person",
        )
        return self.store.set_status(candidate_id, "approved", entry_id=getattr(entry, "id", ""))

    def reject(self, candidate_id: str, note: str = "") -> Candidate | None:
        """Keep one candidate out of the knowledge base, and remember why."""
        return self.store.set_status(candidate_id, "rejected", note=note)

    def approve_all(self) -> list[Candidate]:
        out = []
        for item in list(self.store.pending()):
            done = self.approve(item.id)
            if done is not None:
                out.append(done)
        return out

    # -- reading -----------------------------------------------------------

    def pending(self) -> list[Candidate]:
        return self.store.pending()

    def summary(self) -> dict:
        counts = self.store.counts()
        counts["waiting_for_a_yes"] = counts["pending"] > 0
        return counts


# ---------------------------------------------------------------------------
# A whole conversation, not one message
# ---------------------------------------------------------------------------


def extract_many(messages: Iterable[str], *, language: str | None = None) -> list[Candidate]:
    """Every candidate offered across a list of messages, in order, without repeats."""
    out: list[Candidate] = []
    seen: set[tuple[str, str]] = set()
    for message in messages:
        for candidate in extract(message, language=language):
            if candidate.key in seen:
                continue
            seen.add(candidate.key)
            out.append(candidate)
    return out


def offered_titles(messages: Iterable[str]) -> list[str]:
    """Just the titles of what a conversation offered — for a quick look."""
    return [candidate.title for candidate in extract_many(messages)]


# ---------------------------------------------------------------------------
# A small report, for a log line or the command line
# ---------------------------------------------------------------------------


def report(store: PendingStore) -> str:
    lines = ["pending facts:"]
    for item in store.all():
        lines.append(f"  [{item.status}] {item.title}: {item.body}")
    counts = store.counts()
    lines.append(
        f"pending {counts['pending']}, approved {counts['approved']}, rejected {counts['rejected']}"
    )
    return "\n".join(lines)


def _main(argv: Sequence[str]) -> int:  # pragma: no cover - a small manual tool
    if len(argv) < 2:
        print("usage: learning_from_chats.py <message> [pending_facts.json]")
        return 2
    message = argv[1]
    path = argv[2] if len(argv) > 2 else "pending_facts.json"
    store = PendingStore(path)
    offered = Learner(store).offer(message)
    print(f"offered {len(offered)} candidate(s)")
    print(report(store))
    return 0


if __name__ == "__main__":  # pragma: no cover
    import sys

    raise SystemExit(_main(sys.argv))
