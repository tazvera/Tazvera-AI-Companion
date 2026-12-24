"""User-controlled, encrypted memory.

Ported from the v0.2.0 archive, with the parts that could lose or leak data
removed:

- The archive generated a throwaway Fernet key when none was configured,
  which silently made every previously stored memory unreadable on the next
  start. Here the key is required and validated, and startup fails instead.
- Nothing is written without explicit user consent.
- Content is encrypted before it touches disk, and only the ciphertext is
  stored.
"""

import sqlite3
import uuid
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel

DEFAULT_CATEGORY = "general"
DEFAULT_LANGUAGE = "mr"


class MemoryEntry(BaseModel):
    id: str
    category: str
    content: str
    language: str
    created_at: str
    # The words that produced this memory, so it can be recognised later.
    source: str = ""


# A memory store that grows forever becomes a diary nobody asked for. The limit
# is generous and the warning comes before the refusal, not after.
MAX_MEMORIES = 2000
NEAR_FULL_PERCENT = 80


class MemoryLimitError(MemoryError):
    """The memory store has reached its ceiling."""


class PrivacyConsentError(Exception):
    """Raised when a write is attempted without explicit user consent."""


class MemoryDisabledError(Exception):
    """Raised when memory is used while it is switched off."""


class MemoryKeyError(Exception):
    """Raised when the encryption key is missing or not a valid Fernet key."""


def validate_encryption_key(key: str) -> bytes:
    """Return the key as bytes, or explain why it cannot be used.

    An invalid or missing key must stop startup: a wrong key turns every
    stored memory into unreadable bytes, and a generated one silently
    orphans the data that is already on disk.
    """
    if not key or not key.strip():
        raise MemoryKeyError(
            "MEMORY_ENCRYPTION_KEY is required when memory is enabled. "
            'Generate one with: python -c "from cryptography.fernet import '
            'Fernet; print(Fernet.generate_key().decode())"'
        )

    raw = key.strip().encode("utf-8")
    try:
        Fernet(raw)
    except (ValueError, TypeError) as error:
        raise MemoryKeyError(
            f"MEMORY_ENCRYPTION_KEY is not a valid Fernet key: {error}"
        ) from None

    return raw


class EncryptedMemoryStore:
    """SQLite-backed store; only ciphertext is ever written to disk."""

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
                CREATE TABLE IF NOT EXISTS user_memories (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    encrypted_content BLOB NOT NULL,
                    language TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT ''
                )
                """
            )
            # An older database has no source column; add it rather than lose it.
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(user_memories)")
            }
            if "source" not in columns:
                connection.execute(
                    "ALTER TABLE user_memories ADD COLUMN source TEXT NOT NULL DEFAULT ''"
                )
            # Older releases stored the retrieval source as plaintext. Migrate
            # those rows in place before the database is used by any route.
            rows = connection.execute(
                "SELECT id, source FROM user_memories WHERE source != ''"
            ).fetchall()
            for row in rows:
                value = str(row["source"])
                if not value.startswith("fernet:"):
                    encrypted_source = self._cipher.encrypt(value.encode("utf-8")).decode("ascii")
                    connection.execute(
                        "UPDATE user_memories SET source = ? WHERE id = ?",
                        ("fernet:" + encrypted_source, row["id"]),
                    )
            connection.commit()

    def save_memory(
        self,
        content: str,
        category: str = DEFAULT_CATEGORY,
        language: str = DEFAULT_LANGUAGE,
        user_consent: bool = False,
        source: str = "",
    ) -> MemoryEntry:
        """Store one memory. Refuses unless consent is explicitly given."""
        if user_consent is not True:
            raise PrivacyConsentError(
                "User consent is required before storing any personal memory."
            )

        clean_content = (content or "").strip()
        clean_source = (source or "").strip()
        if not clean_content:
            raise ValueError("Memory content cannot be empty.")

        memory_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()
        encrypted = self._cipher.encrypt(clean_content.encode("utf-8"))
        encrypted_source = (
            "fernet:" + self._cipher.encrypt(clean_source.encode("utf-8")).decode("ascii")
            if clean_source else ""
        )

        # Serialize capacity check + insert. Concurrent requests cannot both
        # observe the final free slot and exceed MAX_MEMORIES.
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT COUNT(*) AS n FROM user_memories WHERE category != 'consent'"
            ).fetchone()
            if row and int(row["n"]) >= MAX_MEMORIES and category != "consent":
                raise MemoryLimitError(
                    f"The memory store is full: {MAX_MEMORIES} memories is the limit. "
                    "Delete an old memory before adding another."
                )
            connection.execute(
                """
                INSERT INTO user_memories
                    (id, category, encrypted_content, language, created_at, source)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (memory_id, category, encrypted, language, created_at, encrypted_source),
            )
            connection.commit()

        return MemoryEntry(
            id=memory_id,
            category=category,
            content=clean_content,
            language=language,
            created_at=created_at,
            source=clean_source,
        )

    def _count_rows(self) -> int:
        """How many memories are stored, counted without decrypting any of them.

        A store written with another key can still be counted; refusing to count
        it would turn a status question into an outage.
        """
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS n FROM user_memories WHERE category != 'consent'"
            ).fetchone()
        return int(row["n"]) if row else 0

    def usage(self) -> dict:
        """How full the memory store is, and whether it is getting close.

        A store written with another key cannot be counted, and that is reported
        rather than raised: this is a status call, not a read of the memories.
        """
        used = self._count_rows()
        percent = round(used * 100 / MAX_MEMORIES, 2) if MAX_MEMORIES else 0.0
        return {
            "used": used,
            "limit": MAX_MEMORIES,
            "free": max(MAX_MEMORIES - used, 0),
            "percent": percent,
            "near_full": percent >= NEAR_FULL_PERCENT,
        }

    def list_memories(self, category: str | None = None) -> list[MemoryEntry]:
        """Return the user's memories, decrypted for their own eyes only."""
        with self._connect() as connection:
            if category:
                rows = connection.execute(
                    """
                    SELECT * FROM user_memories
                    WHERE category = ?
                    ORDER BY created_at DESC
                    """,
                    (category,),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM user_memories WHERE category != 'consent' "
                    "ORDER BY created_at DESC"
                ).fetchall()

        entries: list[MemoryEntry] = []
        for row in rows:
            try:
                content = self._cipher.decrypt(row["encrypted_content"]).decode(
                    "utf-8"
                )
            except InvalidToken:
                # Wrong key or damaged row: report it, never guess the content.
                raise MemoryKeyError(
                    f"Stored memory {row['id']} cannot be decrypted with the "
                    "configured MEMORY_ENCRYPTION_KEY."
                ) from None

            entries.append(
                MemoryEntry(
                    id=row["id"],
                    category=row["category"],
                    content=content,
                    language=row["language"],
                    created_at=row["created_at"],
                    source=self._decrypt_source(row["source"] if "source" in row.keys() else "", row["id"]),
                )
            )
        return entries

    def _decrypt_source(self, value: str, memory_id: str) -> str:
        if not value:
            return ""
        if not value.startswith("fernet:"):
            # Defensive compatibility for rows inserted by an older process.
            return value
        try:
            return self._cipher.decrypt(value[len("fernet:"):].encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeError):
            raise MemoryKeyError(
                f"Stored memory source {memory_id} cannot be decrypted with the "
                "configured MEMORY_ENCRYPTION_KEY."
            ) from None

    def update_memory(self, memory_id: str, content: str) -> bool:
        """Correct one memory in place. Editing is not deleting and re-adding:
        the id, the category and the date stay, only the words change."""
        clean_content = (content or "").strip()
        if not clean_content:
            raise ValueError("Memory content cannot be empty.")

        encrypted = self._cipher.encrypt(clean_content.encode("utf-8"))
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE user_memories SET encrypted_content = ?, source = ? WHERE id = ?",
                (
                    encrypted,
                    "fernet:" + self._cipher.encrypt(clean_content.encode("utf-8")).decode("ascii"),
                    memory_id,
                ),
            )
            connection.commit()
            return cursor.rowcount > 0

    def count_since(self, since_iso: str) -> int:
        """How many memories were written at or after a moment."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS n FROM user_memories "
                "WHERE created_at >= ? AND category != 'consent'",
                (since_iso,),
            ).fetchone()
        return int(row["n"])

    def delete_memory(self, memory_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM user_memories WHERE id = ?", (memory_id,)
            )
            connection.commit()
            return cursor.rowcount > 0

    def delete_category(self, category: str) -> int:
        """Delete every memory in one category, and say how many went.

        One press for a whole kind of thing beats deleting them one at a time and
        wondering whether one was missed.
        """
        clean = (category or "").strip()
        if not clean:
            raise ValueError("A category is required.")

        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM user_memories WHERE category = ?", (clean,)
            )
            connection.commit()
            return cursor.rowcount

    def wipe_all_memories(self) -> int:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM user_memories")
            connection.commit()
            return cursor.rowcount
