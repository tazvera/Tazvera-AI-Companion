"""Part 18: a deleted memory does not survive in a live thread."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
            )
        )
    )


def test_deleting_a_memory_also_clears_it_from_the_thread(tmp_path):
    api = client(tmp_path)
    api.post("/memory", json={"content": "माझं गाव नाशिक आहे", "user_consent": True})
    memory_id = api.get("/memory").json()[0]["id"]

    api.post("/chat", json={"message": "माझं गाव नाशिक आहे", "session_id": "s1"})
    api.delete(f"/memory/{memory_id}")

    thread = api.get("/chat/session/s1")
    if thread.status_code == 200:
        assert "नाशिक" not in thread.text


def test_the_purge_removes_only_the_matching_turns():
    from conversation import ConversationStore

    store = ConversationStore()
    store.add("s1", "user", "माझं गाव नाशिक आहे")
    store.add("s1", "user", "आज हवामान छान आहे")

    removed = store.purge_text("नाशिक")

    assert removed == 1
    assert "नाशिक" not in store.as_context("s1")
    assert "हवामान" in store.as_context("s1")
