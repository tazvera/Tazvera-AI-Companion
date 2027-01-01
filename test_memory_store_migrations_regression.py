import sqlite3
from cryptography.fernet import Fernet
import pytest
from memory import EncryptedMemoryStore, MemoryKeyError, MemoryLimitError, PrivacyConsentError

def make_store(tmp_path, key=None):
    key = key or Fernet.generate_key().decode()
    return EncryptedMemoryStore(str(tmp_path / "mem.db"), key), key

def test_legacy_schema_gets_source_column(tmp_path):
    db = tmp_path / "mem.db"
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE user_memories (id TEXT PRIMARY KEY, category TEXT NOT NULL, encrypted_content BLOB NOT NULL, language TEXT NOT NULL, created_at TEXT NOT NULL)")
    EncryptedMemoryStore(str(db), Fernet.generate_key().decode())
    with sqlite3.connect(db) as c:
        columns = {row[1] for row in c.execute("PRAGMA table_info(user_memories)")}
    assert "source" in columns

def test_plaintext_legacy_source_is_encrypted_during_open(tmp_path):
    store, key = make_store(tmp_path)
    saved = store.save_memory("private note", user_consent=True, source="old source")
    with sqlite3.connect(tmp_path / "mem.db") as c:
        c.execute("UPDATE user_memories SET source='legacy plaintext' WHERE id=?", (saved.id,))
    migrated = EncryptedMemoryStore(str(tmp_path / "mem.db"), key)
    assert migrated.list_memories()[0].source == "legacy plaintext"
    with sqlite3.connect(tmp_path / "mem.db") as c:
        raw = c.execute("SELECT source FROM user_memories WHERE id=?", (saved.id,)).fetchone()[0]
    assert raw.startswith("fernet:")
    assert "legacy plaintext" not in raw

def test_update_keeps_identity_and_category(tmp_path):
    store, _ = make_store(tmp_path)
    saved = store.save_memory("before", category="work", user_consent=True, source="origin")
    assert store.update_memory(saved.id, "after")
    current = store.list_memories()[0]
    assert current.id == saved.id
    assert current.category == "work"
    assert current.content == "after"
    assert current.source == "after"

def test_update_missing_id_returns_false(tmp_path):
    store, _ = make_store(tmp_path)
    assert store.update_memory("missing", "replacement") is False

def test_update_rejects_empty_content(tmp_path):
    store, _ = make_store(tmp_path)
    saved = store.save_memory("before", user_consent=True)
    with pytest.raises(ValueError, match="empty"):
        store.update_memory(saved.id, "  ")

def test_source_is_not_stored_as_plaintext(tmp_path):
    store, _ = make_store(tmp_path)
    store.save_memory("body", source="sensitive origin phrase", user_consent=True)
    with sqlite3.connect(tmp_path / "mem.db") as c:
        raw = c.execute("SELECT source FROM user_memories").fetchone()[0]
    assert "sensitive origin phrase" not in raw

def test_delete_category_only_removes_selected_category(tmp_path):
    store, _ = make_store(tmp_path)
    store.save_memory("a", category="work", user_consent=True)
    store.save_memory("b", category="work", user_consent=True)
    store.save_memory("c", category="personal", user_consent=True)
    assert store.delete_category("work") == 2
    assert [x.content for x in store.list_memories()] == ["c"]

def test_delete_category_rejects_blank_category(tmp_path):
    store, _ = make_store(tmp_path)
    with pytest.raises(ValueError, match="category"):
        store.delete_category("  ")

def test_usage_reports_empty_store(tmp_path):
    store, _ = make_store(tmp_path)
    usage = store.usage()
    assert usage["used"] == 0
    assert usage["free"] == usage["limit"]
    assert usage["percent"] == 0
    assert usage["near_full"] is False

def test_count_since_uses_iso_timestamp(tmp_path):
    store, _ = make_store(tmp_path)
    saved = store.save_memory("entry", user_consent=True)
    assert store.count_since(saved.created_at) == 1
    assert store.count_since("9999-01-01T00:00:00+00:00") == 0

def test_wipe_includes_consent_rows(tmp_path):
    store, _ = make_store(tmp_path)
    store.save_memory("entry", user_consent=True)
    with sqlite3.connect(tmp_path / "mem.db") as c:
        c.execute("INSERT INTO user_memories VALUES (?, ?, ?, ?, ?, ?)", ("consent-id","consent",b"x","en","2025-01-01T00:00:00+00:00",""))
    assert store.wipe_all_memories() == 2

def test_invalid_key_does_not_change_existing_database(tmp_path):
    store, key = make_store(tmp_path)
    store.save_memory("kept", user_consent=True)
    with pytest.raises(MemoryKeyError):
        EncryptedMemoryStore(str(tmp_path / "mem.db"), "bad-key")
    assert store.list_memories()[0].content == "kept"

@pytest.mark.parametrize("consent", [None, False, 0, 1, "true", [], {}])
def test_only_literal_true_grants_consent(tmp_path, consent):
    store, _ = make_store(tmp_path)
    with pytest.raises(PrivacyConsentError):
        store.save_memory("no consent", user_consent=consent)

@pytest.mark.parametrize("content", ["", " ", "\n", "\t", " \n \t "])
def test_whitespace_memory_is_rejected(tmp_path, content):
    store, _ = make_store(tmp_path)
    with pytest.raises(ValueError):
        store.save_memory(content, user_consent=True)
