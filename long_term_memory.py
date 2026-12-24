"""Long-term event memory — older events beyond the rolling conversation window.

Companion facts stay in ``memory.py``. Recent turns stay in ``conversation.py``
(6 turns, RAM only). This module stores **events** (what happened, when) in a
separate encrypted SQLite file so they can be recalled after weeks or months.

Rules:
- Explicit ``user_consent=True`` required to write.
- Fernet encryption at rest; plaintext never written.
- Does not rewrite ``memory.py`` or ``conversation.py``.
- No cloud, no embeddings required (simple lexical search).
"""

from __future__ import annotations

import re
import sqlite3
import uuid
from datetime import date, datetime, timezone

from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel

from memory import MemoryKeyError, validate_encryption_key

DEFAULT_EVENT_LANGUAGE = "mr"


class EventConsentError(PermissionError):
    """Raised when an event is stored without explicit user consent."""


class EventKeyError(MemoryKeyError):
    """Raised when stored events cannot be decrypted with the configured key."""


class EventEntry(BaseModel):
    id: str
    summary: str
    detail: str
    language: str
    occurred_at: str
    created_at: str


ISO_8601 = re.compile(
    r"^\d{4}-\d{2}-\d{2}"
    r"(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?"
    r"(?:Z|[+-]\d{2}:\d{2})?)?$"
)


def validate_occurred_at(value: str | None) -> str:
    """An ISO-8601 date or datetime, or nothing at all.

    A regex alone accepts 2026-02-30, so the value is parsed as well: a date
    that does not exist is refused rather than stored and shown later.
    """
    if value is None or not str(value).strip():
        return _utcnow()

    clean = str(value).strip()
    if not ISO_8601.match(clean):
        raise ValueError(
            "occurred_at must be an ISO-8601 date or datetime, "
            "for example 2026-12-18 or 2026-12-18T10:30:00Z."
        )

    candidate = clean[:-1] + "+00:00" if clean.endswith("Z") else clean
    try:
        if "T" in candidate or " " in candidate:
            return datetime.fromisoformat(candidate).isoformat()
        return date.fromisoformat(candidate).isoformat()
    except ValueError as error:
        raise ValueError(f"occurred_at is not a real date: {error}") from None


def _utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _ts(value: str) -> float:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.timestamp()
    except (TypeError, ValueError, OverflowError):
        return float("-inf")


def _tokens(value: str) -> set[str]:
    edge = " \t\r\n.,;:!?\"'()[]{}<>|/\\…“”‘’।॥·-–—"
    out: set[str] = set()
    for raw in (value or "").split():
        token = raw.strip(edge).casefold()
        if len(token) > 1:
            out.add(token)
    return out


class EncryptedEventStore:
    """SQLite + Fernet store for long-lived events."""

    def __init__(self, db_path: str, encryption_key: str) -> None:
        self._cipher = Fernet(validate_encryption_key(encryption_key))
        self._db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_db(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS user_events (
                    id TEXT PRIMARY KEY,
                    encrypted_summary BLOB NOT NULL,
                    encrypted_detail BLOB NOT NULL,
                    language TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_events_occurred "
                "ON user_events(occurred_at DESC)"
            )
            connection.commit()

    def save_event(
        self,
        summary: str,
        detail: str = "",
        language: str = DEFAULT_EVENT_LANGUAGE,
        occurred_at: str | None = None,
        user_consent: bool = False,
    ) -> EventEntry:
        if not user_consent:
            raise EventConsentError(
                "Explicit user consent is required before storing a long-term event."
            )
        clean_summary = (summary or "").strip()
        clean_detail = (detail or "").strip()
        if not clean_summary:
            raise ValueError("Event summary must not be empty.")

        when = validate_occurred_at(occurred_at)
        created = _utcnow()
        event_id = str(uuid.uuid4())
        enc_summary = self._cipher.encrypt(clean_summary.encode("utf-8"))
        enc_detail = self._cipher.encrypt(clean_detail.encode("utf-8"))

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO user_events
                    (id, encrypted_summary, encrypted_detail, language,
                     occurred_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    enc_summary,
                    enc_detail,
                    language or DEFAULT_EVENT_LANGUAGE,
                    when,
                    created,
                ),
            )
            connection.commit()

        return EventEntry(
            id=event_id,
            summary=clean_summary,
            detail=clean_detail,
            language=language or DEFAULT_EVENT_LANGUAGE,
            occurred_at=when,
            created_at=created,
        )

    def _decrypt_row(self, row: sqlite3.Row) -> EventEntry:
        try:
            summary = self._cipher.decrypt(row["encrypted_summary"]).decode("utf-8")
            detail = self._cipher.decrypt(row["encrypted_detail"]).decode("utf-8")
        except InvalidToken as error:
            raise EventKeyError(
                f"Stored event {row['id']} cannot be decrypted with the "
                "configured encryption key."
            ) from error
        return EventEntry(
            id=row["id"],
            summary=summary,
            detail=detail,
            language=row["language"],
            occurred_at=row["occurred_at"],
            created_at=row["created_at"],
        )

    def count_events(self) -> int:
        """Count event rows without decrypting personal content."""
        with self._connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS n FROM user_events").fetchone()
        return int(row["n"]) if row else 0

    def list_events(self, limit: int | None = None) -> list[EventEntry]:
        query = (
            "SELECT * FROM user_events "
            "ORDER BY occurred_at DESC, created_at DESC"
        )
        params: tuple[int, ...] = ()
        if limit is not None and limit >= 0:
            query += " LIMIT ?"
            params = (limit,)
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._decrypt_row(row) for row in rows]

    def search_events(self, query: str, limit: int = 5) -> list[EventEntry]:
        if limit <= 0:
            return []
        q_tokens = _tokens(query)
        if not q_tokens:
            return []

        ranked: list[tuple[int, float, str, EventEntry]] = []
        for entry in self.list_events():
            hay = _tokens(entry.summary) | _tokens(entry.detail)
            score = len(q_tokens & hay)
            if score <= 0:
                continue
            ranked.append((score, _ts(entry.occurred_at), entry.id, entry))

        ranked.sort(key=lambda item: (-item[0], -item[1], item[2]))
        return [item[3] for item in ranked[:limit]]

    def delete_event(self, event_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM user_events WHERE id = ?", (event_id,)
            )
            connection.commit()
            return cursor.rowcount > 0

    def wipe_all_events(self) -> int:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM user_events")
            connection.commit()
            return cursor.rowcount

    def as_context(self, query: str = "", limit: int = 5) -> str:
        if (query or "").strip():
            events = self.search_events(query, limit=limit)
        else:
            events = self.list_events(limit=limit)
        if not events:
            return ""
        lines = []
        for event in events:
            line = f"- [{event.occurred_at}] {event.summary}"
            if event.detail:
                line += f" — {event.detail}"
            lines.append(line)
        return "[Long-term events]\n" + "\n".join(lines)
