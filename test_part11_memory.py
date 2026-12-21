"""Part 11: decide what is worth remembering, and say what was stored."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from memory_worth import note, worth_remembering


class Echo:
    name = "echo"

    def generate(self, message, language, context=""):
        return "ठीक आहे, समजलं."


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


def test_a_greeting_is_not_worth_keeping():
    keep, reason = worth_remembering("नमस्कार")

    assert keep is False
    assert reason == "a greeting"


def test_a_real_sentence_is_worth_keeping():
    keep, reason = worth_remembering("माझं गाव नाशिक आहे आणि मला चेनबद्दल शिकायचं आहे")

    assert keep is True


def test_a_two_word_answer_is_too_thin():
    keep, reason = worth_remembering("हो बरं")

    assert keep is False


def test_the_note_says_what_happened():
    assert note(True, "kept") == "Saved to memory on this machine."
    assert note(False, "a greeting") == "Not saved: a greeting."


def test_a_greeting_is_not_stored_and_says_so(tmp_path):
    body = client(tmp_path).post(
        "/chat", json={"message": "नमस्कार", "language": "mr", "remember": True, "consent": True}
    ).json()

    assert body["memory_saved"] is False
    assert "Not saved" in body["memory_note"]


def test_a_real_sentence_is_stored_and_says_so(tmp_path):
    body = client(tmp_path).post(
        "/chat",
        json={
            "message": "माझं गाव नाशिक आहे आणि मला चेनबद्दल शिकायचं आहे",
            "language": "mr",
            "remember": True, "consent": True,
        },
    ).json()

    assert body["memory_saved"] is True
    assert body["memory_note"] == "Saved to memory on this machine."
