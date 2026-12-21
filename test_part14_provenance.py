"""Part 14: a memory says when it was learned and from what."""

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


def test_a_memory_carries_its_date_and_its_source(tmp_path):
    api = client(tmp_path)

    api.post(
        "/chat",
        json={
            "message": "माझं गाव नाशिक आहे आणि मला चेनबद्दल शिकायचं आहे",
            "remember": True, "consent": True,
            "language": "mr",
        },
    )

    memory = api.get("/memory").json()[0]
    assert memory["created_at"], "no date"
    assert "नाशिक" in memory["source"], "no source message"


def test_an_older_database_gains_the_column(tmp_path):
    """A memory written before this change must still be readable."""
    from memory import EncryptedMemoryStore

    path = tmp_path / "old.db"
    key = Fernet.generate_key().decode()
    store = EncryptedMemoryStore(db_path=str(path), encryption_key=key)
    store.save_memory(content="जुनी नोंद", user_consent=True)

    again = EncryptedMemoryStore(db_path=str(path), encryption_key=key)
    entries = again.list_memories()

    assert entries[0].content == "जुनी नोंद"
    assert entries[0].source == ""
