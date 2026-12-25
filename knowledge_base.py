"""Facts this machine was told, kept with their source.

This is not a fact-checker and it does not browse. An entry is something the
user typed, with a note of where it came from, and the companion may quote it
back — saying where it came from — instead of inventing an answer.

Plain JSON on the user's own disk: no embeddings, no network, no cloud.
"""

import json
import uuid
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

from memory_retrieval import MemoryRetriever
from memory import MemoryEntry


# A store that grows without a ceiling becomes slow to search and heavy to carry.
# The number is generous: this is a limit, not a target.
MAX_ENTRIES = 5000


class KnowledgeError(ValueError):
    """An entry that cannot be stored."""


def _checked(entry) -> str:
    """The date the fact was last confirmed, or nothing if it has none."""
    checked = getattr(entry, "checked_at", "") or ""
    return f" (checked {checked})" if checked else ""


def split_source(source: str) -> tuple[str, str]:
    """Pull the repository and the commit out of a source line.

    "tazvera/tazvera-chain @ ec5e3c0" becomes ("tazvera/tazvera-chain", "ec5e3c0").
    A source that is only a URL keeps the host and has no commit.
    """
    text = (source or "").strip()
    if not text:
        return "", ""
    if "@" in text:
        repository, _, commit = text.partition("@")
        return repository.strip(), commit.strip()
    return text, ""


@dataclass(frozen=True)
class KnowledgeEntry:
    id: str
    title: str
    body: str
    source: str
    language: str
    created_at: str
    # "person" when somebody told us, "shipped" when it came with the project.
    # The two are never presented as the same thing.
    origin: str = "person"
    # Where a shipped fact came from, split out so it can be checked: a source
    # string such as "tazvera/tazvera-chain @ ec5e3c0".
    repository: str = ""
    commit: str = ""
    # A correction keeps the old fact: it points at what it replaced, and the
    # replaced one is marked, so the history is readable.
    supersedes: str = ""
    superseded_by: str = ""
    # When the fact was last confirmed. Shown with the answer, so an old fact
    # looks old instead of looking current.
    checked_at: str = ""
    # A fact the person says is wrong. It is kept, and it is not used again.
    rejected: bool = False
    rejected_reason: str = ""


@dataclass
class KnowledgeBase:
    path: Path = field(default_factory=lambda: Path("knowledge.json"))
    _entries: list[KnowledgeEntry] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.path = Path(self.path)
        self._entries = self._load()

    # --- storage ---------------------------------------------------------
    def _load(self) -> list[KnowledgeEntry]:
        if not self.path.is_file():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            # A corrupt file is not a reason to refuse to start.
            return []

        entries = []
        for item in raw if isinstance(raw, list) else []:
            try:
                entries.append(KnowledgeEntry(**item))
            except (TypeError, KeyError):
                continue
        return entries

    # --- audit -----------------------------------------------------------
    @property
    def history_path(self) -> Path:
        return self.path.with_suffix(self.path.suffix + ".history.json")

    def _audit(self, action: str, entry_id: str, detail: str = "") -> None:
        """One line per change: what happened, to which fact, and when.

        No words from the fact are copied here — the fact itself is the record of
        its own text. This is the trail of who did what.
        """
        line = {
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "action": action,
            "entry_id": entry_id,
            "detail": (detail or "")[:200],
            "actor": "person",
        }
        try:
            self.history_path.parent.mkdir(parents=True, exist_ok=True)
            existing = []
            if self.history_path.is_file():
                try:
                    existing = json.loads(self.history_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    existing = []
            existing.append(line)
            # A trail longer than this stops being a trail and becomes a hoard.
            self.history_path.write_text(
                json.dumps(existing[-500:], ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError:
            pass  # a failed audit must never stop the change itself

    def audit(self, limit: int = 50) -> list[dict]:
        if not self.history_path.is_file():
            return []
        try:
            lines = json.loads(self.history_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        return list(reversed(lines))[:limit]

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps([asdict(entry) for entry in self._entries], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # --- use -------------------------------------------------------------
    def add(
        self,
        title: str,
        body: str,
        source: str = "",
        language: str = "mr",
        origin: str = "person",
    ) -> KnowledgeEntry:
        clean_title = (title or "").strip()
        clean_body = (body or "").strip()

        if not clean_title:
            raise KnowledgeError("A knowledge entry needs a title.")
        if not clean_body:
            raise KnowledgeError("A knowledge entry needs a body.")

        if len(self._entries) >= MAX_ENTRIES:
            raise KnowledgeError(
                f"The fact store is full: {MAX_ENTRIES} facts is the limit. "
                "Reject or delete an old fact before adding another."
            )

        clean_source = (source or "").strip()
        if origin == "shipped" and not clean_source:
            # A shipped fact without provenance is a rumour with a nice font.
            raise KnowledgeError("A shipped fact needs a source.")
        if origin != "shipped" and not clean_source:
            clean_source = "तुम्ही सांगितलं"

        repository, commit = split_source(clean_source)

        entry = KnowledgeEntry(
            id=uuid.uuid4().hex[:12],
            title=clean_title[:200],
            body=clean_body[:4000],
            source=clean_source[:300],
            language=language,
            created_at=datetime.now(timezone.utc).isoformat(),
            origin="shipped" if origin == "shipped" else "person",
            repository=repository if origin == "shipped" else "",
            commit=commit if origin == "shipped" else "",
            checked_at=datetime.now(timezone.utc).date().isoformat(),
        )
        self._entries.append(entry)
        self._save()
        self._audit("add", entry.id, entry.title)
        return entry

    def all(self) -> list[KnowledgeEntry]:
        return list(self._entries)

    def correct(self, entry_id: str, title: str, body: str, source: str = "") -> KnowledgeEntry:
        """Replace a fact's words, keeping the old version as history.

        The id stays the same. A link somebody saved yesterday still opens the
        fact today, and the trail still points at one thing rather than a chain of
        new ids.
        """
        old = next((entry for entry in self._entries if entry.id == entry_id), None)
        if old is None:
            raise KnowledgeError("That fact does not exist.")

        versions = sum(1 for entry in self._entries if entry.id.startswith(f"{entry_id}#v"))
        history_id = f"{entry_id}#v{versions + 1}"

        history = replace(
            old,
            id=history_id,
            superseded_by=entry_id,
            checked_at=old.checked_at,
        )
        updated = replace(
            old,
            title=title,
            body=body,
            source=(source or old.source).strip()[:300],
            checked_at=datetime.now(timezone.utc).date().isoformat(),
            supersedes=history_id,
            rejected=False,
            rejected_reason="",
        )

        self._entries = [
            updated if entry.id == entry_id else entry for entry in self._entries
        ]
        self._entries.append(history)
        self._save()
        self._audit("correct", entry_id, f"version {versions + 2}, kept as {history_id}")
        return updated

    def restore_version(self, entry_id: str, version_id: str) -> KnowledgeEntry:
        """Make an older version current again, keeping the one it replaces.

        Undoing a correction is still a correction: nothing is thrown away.
        """
        current = next((entry for entry in self._entries if entry.id == entry_id), None)
        if current is None:
            raise KnowledgeError("That fact does not exist.")

        version = next(
            (
                entry
                for entry in self._entries
                if entry.id == version_id and entry.id.startswith(f"{entry_id}#v")
            ),
            None,
        )
        if version is None:
            raise KnowledgeError("That version of the fact does not exist.")

        return self.correct(
            entry_id,
            title=version.title,
            body=version.body,
            source=version.source,
        )

    def reject(
        self, entry_id: str, reason: str = "", contradicted_with: str = ""
    ) -> KnowledgeEntry:
        """Mark a fact wrong without deleting it: the record of being wrong stays.

        ``contradicted_with`` names the other fact it disagreed with, so the trail
        can say why it went, not only that it went.
        """
        found = False
        updated = []
        for entry in self._entries:
            if entry.id == entry_id:
                found = True
                updated.append(
                    replace(entry, rejected=True, rejected_reason=(reason or "").strip()[:300])
                )
            else:
                updated.append(entry)

        if not found:
            raise KnowledgeError("That fact does not exist.")

        self._entries = updated
        self._save()
        if contradicted_with:
            self._audit(
                "reject_contradicted",
                entry_id,
                f"contradicted by {contradicted_with}" + (f": {reason}" if reason else ""),
            )
        else:
            self._audit("reject", entry_id, reason)
        return next(entry for entry in self._entries if entry.id == entry_id)

    def restore(self, entry_id: str) -> KnowledgeEntry:
        """Undo a rejection: the fact comes back into use, with no reason left."""
        found = False
        updated = []
        for entry in self._entries:
            if entry.id == entry_id:
                found = True
                updated.append(replace(entry, rejected=False, rejected_reason=""))
            else:
                updated.append(entry)

        if not found:
            raise KnowledgeError("That fact does not exist.")

        self._entries = updated
        self._save()
        self._audit("restore", entry_id)
        return next(entry for entry in self._entries if entry.id == entry_id)

    def usage(self) -> dict:
        """How full the store is. A number a person can act on before it refuses."""
        used = len(self._entries)
        return {
            "used": used,
            "limit": MAX_ENTRIES,
            "free": max(MAX_ENTRIES - used, 0),
            "percent": round(used * 100 / MAX_ENTRIES, 2) if MAX_ENTRIES else 0.0,
        }

    def current(self) -> list[KnowledgeEntry]:
        """The facts still in force: not replaced, and not rejected."""
        return [
            entry for entry in self._entries if not entry.superseded_by and not entry.rejected
        ]

    def delete(self, entry_id: str) -> bool:
        before = len(self._entries)
        self._entries = [e for e in self._entries if e.id != entry_id]
        if len(self._entries) != before:
            self._save()
            return True
        return False

    def search(self, query: str, limit: int = 3) -> list[KnowledgeEntry]:
        """Reuse the memory ranking, so one notion of relevance serves both."""
        if not (query or "").strip() or limit <= 0:
            return []

        in_force = self.current()
        by_id = {entry.id: entry for entry in in_force}
        as_memory = [
            MemoryEntry(
                id=entry.id,
                category="knowledge",
                content=f"{entry.title} {entry.body}",
                language=entry.language,
                created_at=entry.created_at,
            )
            for entry in in_force
        ]

        ranked = MemoryRetriever().retrieve(as_memory, query, limit=limit)
        return [by_id[item.id] for item in ranked if item.id in by_id]

    def as_context(self, query: str, limit: int = 3) -> str:
        # Look wider than we will use, so the person's own words are not pushed
        # out by documentation that happens to score a little higher.
        hits = self.search(query, limit=max(limit * 3, limit))

        if len(hits) > limit:
            told_first = [entry for entry in hits if entry.origin != "shipped"]
            shipped_rest = [entry for entry in hits if entry.origin == "shipped"]
            hits = (told_first + shipped_rest)[:limit]
        if not hits:
            return ""

        told = [entry for entry in hits if entry.origin != "shipped"]
        shipped = [entry for entry in hits if entry.origin == "shipped"]

        lines: list[str] = []
        if told:
            lines.append("[What the person told you]")
            for entry in told:
                source = f" (source: {entry.source})" if entry.source else " (no source given)"
                lines.append(f"- {entry.title}: {entry.body}{source}{_checked(entry)}")
        if shipped:
            lines.append("[Shipped facts, each with its source]")
            for entry in shipped:
                source = f" (source: {entry.source})" if entry.source else " (no source given)"
                lines.append(f"- {entry.title}: {entry.body}{source}{_checked(entry)}")
        if not lines:
            return ""
        return "\n".join(lines)

    def conflicts_among(self, hits: list[KnowledgeEntry]) -> list[dict]:
        """Number-disagreements among the hits for this turn only."""
        from contradictions import find as find_contradictions

        return find_contradictions(hits)

    def ground_answer(self, answer: str, hits: list[KnowledgeEntry] | None = None) -> dict:
        """Say whether the reply draws on the retrieved facts.

        This is not a fact-checker. It only measures token overlap with the
        hits that were offered for this turn, so a made-up answer is labelled
        GUESS/UNSOURCED instead of looking sourced.
        """
        hits = list(hits or [])
        if not hits:
            return {
                "status": "no_hits",
                "label": "GUESS",
                "matched_ids": [],
                "matched_titles": [],
            }

        answer_tokens = _content_tokens(answer)
        if not answer_tokens:
            return {
                "status": "ungrounded",
                "label": "UNSOURCED",
                "matched_ids": [],
                "matched_titles": [],
            }

        matched: list[KnowledgeEntry] = []
        for entry in hits:
            fact_tokens = _content_tokens(f"{entry.title} {entry.body}")
            if not fact_tokens:
                continue
            overlap = answer_tokens & fact_tokens
            need = max(1, min(3, max(1, len(fact_tokens) // 4)))
            if len(overlap) >= need:
                matched.append(entry)

        if not matched:
            return {
                "status": "ungrounded",
                "label": "UNSOURCED",
                "matched_ids": [],
                "matched_titles": [],
            }

        if len(matched) >= len(hits):
            status = "grounded"
        elif len(matched) >= 1:
            status = "partial"
        else:
            status = "ungrounded"
        return {
            "status": status,
            "label": "SOURCE",
            "matched_ids": [entry.id for entry in matched],
            "matched_titles": [entry.title for entry in matched],
        }


def _content_tokens(text: str) -> set[str]:
    """Words that can signal content, not grammar glue."""
    import re

    raw = re.findall(r"[\w\u0900-\u097F]+", (text or "").casefold())
    stop = {
        "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
        "to", "of", "in", "on", "for", "and", "or", "but", "with", "as", "by",
        "at", "from", "it", "this", "that", "these", "those", "i", "you", "he",
        "she", "we", "they", "me", "my", "your", "his", "her", "our", "their",
        "not", "no", "yes", "do", "does", "did", "have", "has", "had",
        "आहे", "आहेत", "हे", "ही", "होते", "होती", "आणि", "किंवा", "च्या", "ची",
        "चे", "ला", "ना", "मध्ये", "एक", "तो", "ती", "ते",
        "है", "हैं", "के", "की", "का", "में", "से", "पर", "और", "या",
    }
    return {token for token in raw if len(token) > 1 and token not in stop}
