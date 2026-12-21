"""Part 15: a day of memories has a limit, and the limit is said out loud."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Echo:
    name = "echo"

    def generate(self, message, language, context=""):
        return "ठीक आहे."


def client(tmp_path, cap=2):
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
                memory_daily_max=cap,
            ),
            provider=Echo(),
        )
    )


MESSAGE = "माझं गाव नाशिक आहे आणि मला चेनबद्दल शिकायचं आहे"


def test_the_cap_stops_a_third_memory_and_says_so(tmp_path):
    api = client(tmp_path, cap=2)

    first = api.post("/chat", json={"message": MESSAGE, "remember": True, "consent": True}).json()
    second = api.post("/chat", json={"message": MESSAGE + " आज", "remember": True, "consent": True}).json()
    third = api.post("/chat", json={"message": MESSAGE + " उद्या", "remember": True, "consent": True}).json()

    assert first["memory_saved"] is True
    assert second["memory_saved"] is True
    assert third["memory_saved"] is False
    assert "daily limit" in third["memory_note"]
    assert len(api.get("/memory").json()) == 2


def test_the_limit_does_not_stop_the_answer(tmp_path):
    api = client(tmp_path, cap=1)
    api.post("/chat", json={"message": MESSAGE, "remember": True, "consent": True})

    third = api.post("/chat", json={"message": MESSAGE + " पुन्हा", "remember": True, "consent": True}).json()

    assert third["reply"]
    assert third["memory_saved"] is False


def test_the_setting_is_read_from_the_environment(monkeypatch):
    from config import load_settings

    monkeypatch.setenv("MEMORY_DAILY_MAX", "7")

    assert load_settings().memory_daily_max == 7
