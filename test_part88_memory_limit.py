"""Part 88: the memory store has a ceiling, and warns before it."""

import pytest
from cryptography.fernet import Fernet

import memory
from memory import EncryptedMemoryStore, MemoryLimitError


def store(tmp_path):
    return EncryptedMemoryStore(
        db_path=str(tmp_path / "memory.db"),
        encryption_key=Fernet.generate_key().decode(),
    )


def test_the_ceiling_is_generous():
    assert 500 <= memory.MAX_MEMORIES <= 20000


def test_it_refuses_past_the_ceiling(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MAX_MEMORIES", 1)
    keeper = store(tmp_path)
    keeper.save_memory(content="पहिली आठवण", user_consent=True)

    with pytest.raises(MemoryLimitError, match="full"):
        keeper.save_memory(content="दुसरी आठवण", user_consent=True)


def test_the_warning_comes_before_the_refusal(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MAX_MEMORIES", 10)
    keeper = store(tmp_path)
    for number in range(8):
        keeper.save_memory(content=f"आठवण क्रमांक {number} बद्दल काहीतरी", user_consent=True)

    usage = keeper.usage()

    assert usage["used"] == 8
    assert usage["near_full"] is True
    assert usage["free"] == 2


def test_a_small_store_is_not_near_full(tmp_path):
    keeper = store(tmp_path)
    keeper.save_memory(content="एकच आठवण आहे इथे", user_consent=True)

    assert keeper.usage()["near_full"] is False


def test_capabilities_says_it(tmp_path):
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    api = TestClient(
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

    body = api.get("/capabilities").json()

    assert body["memory"]["limit"] == memory.MAX_MEMORIES
    assert body["memory"]["used"] == 0
