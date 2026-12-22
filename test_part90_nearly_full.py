"""Part 90: a nearly full store is said in the answer, not only in the drawer."""

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

import memory
from config import Settings
from main import create_app


class Echo:
    name = "echo"

    def generate(self, message, language, context=""):
        return "ठीक आहे, समजलं."


def build(tmp_path):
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


def test_a_nearly_full_store_is_named_in_the_answer(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MAX_MEMORIES", 10)
    api = build(tmp_path)
    for number in range(8):
        api.post(
            "/memory",
            json={"content": f"माझी आठवण क्रमांक {number} आहे आणि ती खरी आहे", "user_consent": True},
        )

    body = api.post("/chat", json={"message": "आज मला काय करायचं आहे ते सांगा", "language": "mr"}).json()

    assert body["notice"]
    assert "full" in body["notice"]
    assert "8 of 10" in body["notice"]


def test_a_roomy_store_says_nothing(tmp_path):
    api = build(tmp_path)
    api.post("/memory", json={"content": "एक आठवण आहे इथे बरं का", "user_consent": True})

    body = api.post("/chat", json={"message": "आज मला काय करायचं आहे ते सांगा", "language": "mr"}).json()

    assert not (body["notice"] and "full" in body["notice"])
