import sqlite3

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from memory import (
    EncryptedMemoryStore,
    MemoryKeyError,
    PrivacyConsentError,
    validate_encryption_key,
)

SECRET_TEXT = "माझा खाजगी नंबर 9876543210 आहे"


def make_store(tmp_path, key: str | None = None) -> EncryptedMemoryStore:
    return EncryptedMemoryStore(
        db_path=str(tmp_path / "memory.db"),
        encryption_key=key or Fernet.generate_key().decode(),
    )


# --- key handling ----------------------------------------------------------


def test_missing_key_is_rejected():
    with pytest.raises(MemoryKeyError, match="MEMORY_ENCRYPTION_KEY"):
        validate_encryption_key("")


def test_invalid_key_is_rejected():
    with pytest.raises(MemoryKeyError, match="not a valid Fernet key"):
        validate_encryption_key("not-a-fernet-key")


def test_valid_key_is_accepted():
    key = Fernet.generate_key().decode()

    assert validate_encryption_key(key) == key.encode("utf-8")


def test_store_refuses_to_start_without_a_key(tmp_path):
    with pytest.raises(MemoryKeyError):
        EncryptedMemoryStore(db_path=str(tmp_path / "m.db"), encryption_key="")


# --- storing ---------------------------------------------------------------


def test_saving_requires_explicit_consent(tmp_path):
    store = make_store(tmp_path)

    with pytest.raises(PrivacyConsentError):
        store.save_memory(SECRET_TEXT, user_consent=False)

    assert store.list_memories() == []


def test_consent_must_be_true_not_truthy(tmp_path):
    store = make_store(tmp_path)

    with pytest.raises(PrivacyConsentError):
        store.save_memory(SECRET_TEXT, user_consent=1)  # type: ignore[arg-type]


def test_empty_content_is_rejected(tmp_path):
    store = make_store(tmp_path)

    with pytest.raises(ValueError, match="empty"):
        store.save_memory("   ", user_consent=True)


def test_memory_is_encrypted_at_rest(tmp_path):
    store = make_store(tmp_path)
    store.save_memory(SECRET_TEXT, category="personal", language="mr", user_consent=True)

    connection = sqlite3.connect(tmp_path / "memory.db")
    blob = connection.execute("SELECT encrypted_content FROM user_memories").fetchone()[0]
    connection.close()

    assert SECRET_TEXT.encode("utf-8") not in blob


def test_saved_memory_is_returned_decrypted(tmp_path):
    store = make_store(tmp_path)
    saved = store.save_memory(SECRET_TEXT, category="personal", user_consent=True)

    entries = store.list_memories()

    assert [entry.id for entry in entries] == [saved.id]
    assert entries[0].content == SECRET_TEXT
    assert entries[0].category == "personal"


def test_memories_can_be_filtered_by_category(tmp_path):
    store = make_store(tmp_path)
    store.save_memory("first", category="personal", user_consent=True)
    store.save_memory("second", category="work", user_consent=True)

    assert [entry.content for entry in store.list_memories(category="work")] == ["second"]


def test_wrong_key_cannot_decrypt_existing_memories(tmp_path):
    store = make_store(tmp_path)
    store.save_memory(SECRET_TEXT, user_consent=True)

    other = EncryptedMemoryStore(
        db_path=str(tmp_path / "memory.db"),
        encryption_key=Fernet.generate_key().decode(),
    )

    with pytest.raises(MemoryKeyError, match="cannot be decrypted"):
        other.list_memories()


# --- deleting --------------------------------------------------------------


def test_single_memory_can_be_deleted(tmp_path):
    store = make_store(tmp_path)
    saved = store.save_memory(SECRET_TEXT, user_consent=True)

    assert store.delete_memory(saved.id) is True
    assert store.list_memories() == []


def test_deleting_an_unknown_memory_reports_false(tmp_path):
    assert make_store(tmp_path).delete_memory("does-not-exist") is False


def test_all_memories_can_be_wiped(tmp_path):
    store = make_store(tmp_path)
    store.save_memory("one", user_consent=True)
    store.save_memory("two", user_consent=True)

    assert store.wipe_all_memories() == 2
    assert store.list_memories() == []


# --- HTTP endpoints --------------------------------------------------------


def memory_settings(tmp_path, **overrides) -> Settings:
    defaults = {
        "memory_enabled": True,
        "memory_encryption_key": Fernet.generate_key().decode(),
        "memory_db_path": str(tmp_path / "api.db"),
    }
    defaults.update(overrides)
    return Settings(**defaults)


def test_memory_endpoint_is_503_when_disabled():
    client = TestClient(create_app(Settings()))

    response = client.post(
        "/memory",
        json={"content": "hello", "user_consent": True},
    )

    assert response.status_code == 503
    assert "disabled" in response.json()["detail"]


def test_memory_can_be_saved_and_listed(tmp_path):
    client = TestClient(create_app(memory_settings(tmp_path)))

    created = client.post(
        "/memory",
        json={"content": SECRET_TEXT, "category": "personal", "user_consent": True},
    )

    assert created.status_code == 201
    assert created.json()["content"] == SECRET_TEXT

    listed = client.get("/memory").json()
    assert [entry["content"] for entry in listed] == [SECRET_TEXT]


def test_memory_endpoint_requires_consent(tmp_path):
    client = TestClient(create_app(memory_settings(tmp_path)))

    response = client.post("/memory", json={"content": SECRET_TEXT})

    assert response.status_code == 403
    assert client.get("/memory").json() == []


def test_memory_endpoint_rejects_empty_content(tmp_path):
    client = TestClient(create_app(memory_settings(tmp_path)))

    response = client.post("/memory", json={"content": "  ", "user_consent": True})

    assert response.status_code == 422


def test_memory_endpoint_delete_and_wipe(tmp_path):
    client = TestClient(create_app(memory_settings(tmp_path)))
    first = client.post("/memory", json={"content": "one", "user_consent": True}).json()
    client.post("/memory", json={"content": "two", "user_consent": True})

    assert client.delete(f"/memory/{first['id']}").json() == {"deleted": True}
    assert client.delete("/memory/unknown").status_code == 404
    assert client.delete("/memory").json() == {"wiped_count": 1}


def test_stored_memory_is_not_exposed_in_health(tmp_path):
    client = TestClient(create_app(memory_settings(tmp_path)))
    client.post("/memory", json={"content": SECRET_TEXT, "user_consent": True})

    assert SECRET_TEXT not in client.get("/health").text


def test_unicode_punctuation_does_not_turn_greetings_into_memories():
    from memory_worth import worth_remembering

    assert worth_remembering("नमस्कार।") == (False, "a greeting")
    assert worth_remembering("नमस्कार भाऊ!!!") == (False, "a greeting")
    assert worth_remembering("Hello…") == (False, "a greeting")
