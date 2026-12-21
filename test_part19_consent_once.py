"""Part 19: the question is asked once, on the first memory, and never again."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Echo:
    name = "echo"

    def generate(self, message, language, context=""):
        return "ठीक आहे."


def client(tmp_path):
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
            ),
            provider=Echo(),
        )
    )


MESSAGE = "माझं गाव नाशिक आहे आणि मला चेनबद्दल शिकायचं आहे"


def test_the_first_memory_is_a_question(tmp_path):
    api = client(tmp_path)

    body = api.post("/chat", json={"message": MESSAGE, "remember": True}).json()

    assert body["memory_saved"] is False
    assert "May I keep this" in body["memory_note"]
    assert api.get("/memory").json() == []


def test_after_the_answer_it_never_asks_again(tmp_path):
    api = client(tmp_path)
    api.post("/chat", json={"message": MESSAGE, "remember": True})
    api.post("/chat", json={"message": MESSAGE, "remember": True, "consent": True})

    body = api.post("/chat", json={"message": MESSAGE + " आज", "remember": True}).json()

    assert body["memory_saved"] is True
    assert body["memory_note"] == "Saved to memory on this machine."


def test_a_no_is_obeyed_and_said_out_loud(tmp_path):
    api = client(tmp_path)

    body = api.post(
        "/chat", json={"message": MESSAGE, "remember": True, "consent": False}
    ).json()

    assert body["memory_saved"] is False
    assert "you said no" in body["memory_note"]
    assert api.get("/memory").json() == []
