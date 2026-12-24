"""Memory lifecycle regression tests: encrypted sources, recall, and deletion."""

import sqlite3

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

import memory as memory_module
from config import Settings
from main import create_app
from memory import EncryptedMemoryStore, MemoryLimitError


def store_at(path, key):
    return EncryptedMemoryStore(str(path), key)


class Recorder:
    name = "recorder"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        self.contexts.append(context)
        return "ठीक आहे."


def api_at(tmp_path, provider=None):
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "knowledge.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
            ),
            provider=provider,
        )
    )


def test_retrieval_source_is_encrypted_at_rest(tmp_path):
    path = tmp_path / "memory.db"
    key = Fernet.generate_key().decode()
    source = "secret source phrase 99112233"
    store = store_at(path, key)

    saved = store.save_memory(
        "private memory body",
        source=source,
        user_consent=True,
    )

    raw = path.read_bytes()
    assert source.encode() not in raw
    assert b"private memory body" not in raw
    assert store.list_memories()[0].source == source
    assert saved.source == source


def test_legacy_plaintext_source_is_migrated_on_open(tmp_path):
    path = tmp_path / "legacy.db"
    key = Fernet.generate_key().decode()
    cipher = Fernet(key.encode())
    body = "legacy private memory"
    source = "legacy secret source"
    with sqlite3.connect(path) as db:
        db.execute(
            """CREATE TABLE user_memories (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                encrypted_content BLOB NOT NULL,
                language TEXT NOT NULL,
                created_at TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT ''
            )"""
        )
        db.execute(
            "INSERT INTO user_memories VALUES (?, ?, ?, ?, ?, ?)",
            ("legacy-id", "general", cipher.encrypt(body.encode()), "en", "2026-12-24T00:00:00+00:00", source),
        )
        db.commit()

    store = store_at(path, key)

    assert store.list_memories()[0].source == source
    assert source.encode() not in path.read_bytes()


def test_capacity_check_is_atomic_and_consent_is_checked_first(tmp_path, monkeypatch):
    monkeypatch.setattr(memory_module, "MAX_MEMORIES", 1)
    store = store_at(tmp_path / "memory.db", Fernet.generate_key().decode())
    store.save_memory("first memory", user_consent=True)

    with pytest.raises(memory_module.PrivacyConsentError):
        store.save_memory("no consent", user_consent=False)

    with pytest.raises(MemoryLimitError):
        store.save_memory("second memory", user_consent=True)

    assert [entry.content for entry in store.list_memories()] == ["first memory"]


def test_category_delete_purges_matching_live_chat_turns(tmp_path):
    provider = Recorder()
    api = api_at(tmp_path, provider)
    text = "कुटुंबाबद्दल खास आठवण क्रमांक 731 आहे"
    api.post("/memory", json={"content": text, "category": "family", "user_consent": True})
    api.post("/chat", json={"message": text, "session_id": "family-session"})

    result = api.delete("/memory/category/family")
    assert result.status_code == 200
    assert result.json()["deleted"] == 1
    api.post("/chat", json={"message": "आता पुढे काय?", "session_id": "family-session"})
    assert text not in provider.contexts[-1]


def test_wipe_purges_all_live_chat_memory_text(tmp_path):
    provider = Recorder()
    api = api_at(tmp_path, provider)
    text = "माझा जुना गुप्त पत्ता 884422"
    api.post("/memory", json={"content": text, "user_consent": True})
    api.post("/chat", json={"message": text, "session_id": "wipe-session"})

    result = api.delete("/memory")
    assert result.status_code == 200
    assert result.json()["wiped_count"] == 1
    api.post("/chat", json={"message": "आता पुढे काय?", "session_id": "wipe-session"})
    assert text not in provider.contexts[-1]


def test_edit_purges_the_old_text_from_live_chat_turns(tmp_path):
    provider = Recorder()
    api = api_at(tmp_path, provider)
    old = "माझं जुनं गाव नाशिक आहे"
    api.post("/memory", json={"content": old, "user_consent": True})
    memory_id = api.get("/memory").json()[0]["id"]
    api.post("/chat", json={"message": old, "session_id": "edit-session"})

    result = api.patch(
        f"/memory/{memory_id}",
        json={"content": "माझं नवीन गाव पुणे आहे"},
    )
    assert result.status_code == 200
    api.post("/chat", json={"message": "आता पुढे काय?", "session_id": "edit-session"})
    assert old not in provider.contexts[-1]


def test_chat_reports_full_store_without_failing_the_reply(tmp_path, monkeypatch):
    monkeypatch.setattr(memory_module, "MAX_MEMORIES", 1)
    api = api_at(tmp_path)

    first = api.post(
        "/chat",
        json={
            "message": "पहिली कामाची आठवण सुरक्षित ठेवायची आहे",
            "remember": True,
            "consent": True,
            "language": "mr",
        },
    )
    assert first.status_code == 200
    assert first.json()["memory_saved"] is True

    response = api.post(
        "/chat",
        json={
            "message": "माझ्या कामाबद्दल ही दुसरी आठवण जतन करावी",
            "remember": True,
            "language": "mr",
        },
    )

    assert response.status_code == 200
    assert response.json()["memory_saved"] is False
    assert "limit" in response.json()["memory_note"].lower()



def test_event_list_limit_is_applied_before_decryption(tmp_path):
    from long_term_memory import EncryptedEventStore

    path = tmp_path / "events.db"
    store = EncryptedEventStore(str(path), Fernet.generate_key().decode())
    old = store.save_event(summary="old event", occurred_at="2020-01-01", user_consent=True)
    newest = store.save_event(summary="newest event", occurred_at="2026-12-24", user_consent=True)
    with sqlite3.connect(path) as db:
        db.execute(
            "UPDATE user_events SET encrypted_summary = ? WHERE id = ?",
            (b"corrupted older row", old.id),
        )
        db.commit()

    assert store.count_events() == 2
    assert [entry.summary for entry in store.list_events(limit=1)] == [newest.summary]


def test_wrong_event_key_does_not_break_chat_and_listing_fails_closed(tmp_path):
    class Recorder:
        name = "recorder"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "ठीक आहे."

    db_path = str(tmp_path / "memory.db")
    first_key = Fernet.generate_key().decode()
    first = TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "knowledge.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=first_key,
                memory_db_path=db_path,
            )
        )
    )
    saved = first.post(
        "/events",
        json={"summary": "गुप्त जुनी घटना 9911", "user_consent": True},
    )
    assert saved.status_code == 200

    provider = Recorder()
    second = TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "knowledge.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=db_path,
            ),
            provider=provider,
        )
    )

    response = second.post("/chat", json={"message": "आज हवामान कसं आहे?"})
    assert response.status_code == 200
    assert "गुप्त जुनी घटना" not in provider.contexts[0]
    listing = second.get("/events")
    assert listing.status_code == 500
    assert "cannot be decrypted" in listing.json()["detail"]



def test_public_api_cannot_spoof_internal_consent_category(tmp_path):
    api = api_at(tmp_path)

    response = api.post(
        "/memory",
        json={"content": "not a consent grant", "category": "consent", "user_consent": True},
    )

    assert response.status_code == 422
    assert api.get("/memory").json() == []
