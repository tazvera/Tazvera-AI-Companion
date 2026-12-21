"""Part 12: nothing is stored unless the person asked for it."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Echo:
    name = "echo"

    def generate(self, message, language, context=""):
        return "ठीक आहे."


def build(tmp_path):
    return create_app(
        Settings(
            knowledge_path=str(tmp_path / "k.json"),
            ecosystem_seed=False,
            memory_enabled=True,
            memory_encryption_key=Fernet.generate_key().decode(),
            memory_db_path=str(tmp_path / "memory.db"),
        ),
        provider=Echo(),
    )


def test_without_the_box_ticked_nothing_is_kept(tmp_path):
    app = build(tmp_path)
    client = TestClient(app)

    client.post(
        "/chat",
        json={"message": "माझं गाव नाशिक आहे आणि मला चेनबद्दल शिकायचं आहे", "remember": False},
    )

    assert app.state.memory.list_memories() == []


def test_with_the_box_ticked_it_is_kept(tmp_path):
    app = build(tmp_path)
    client = TestClient(app)

    client.post(
        "/chat",
        json={"message": "माझं गाव नाशिक आहे आणि मला चेनबद्दल शिकायचं आहे", "remember": True, "consent": True},
    )

    assert len(app.state.memory.list_memories()) == 1


def test_a_thread_is_not_written_to_disk(tmp_path):
    """The thread lives in memory for the length of the session, nothing more."""
    app = build(tmp_path)
    client = TestClient(app)

    client.post(
        "/chat",
        json={"message": "माझं गाव नाशिक आहे आणि मला चेनबद्दल शिकायचं आहे", "session_id": "s1"},
    )

    written = {path.name for path in tmp_path.iterdir()}
    assert "s1" not in written
    assert not any("conversation" in name for name in written)
