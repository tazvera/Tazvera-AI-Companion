"""Part 21: weak matches are dropped, not sent to the model."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Recorder:
    name = "recorder"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        self.contexts.append(context)
        return "ठीक आहे."


def build(tmp_path):
    provider = Recorder()
    api = TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
            ),
            provider=provider,
        )
    )
    return api, provider


def test_a_fact_that_does_not_match_is_not_sent(tmp_path):
    api, provider = build(tmp_path)
    api.post(
        "/knowledge",
        json={"title": "फी", "body": "व्यवहाराची फी चेनवर ठरते", "source": "tazvera/chain @ 1"},
    )

    api.post("/chat", json={"message": "मला पावसाळ्यातली गाणी आवडतात"})

    assert all("व्यवहाराची फी" not in context for context in provider.contexts)


def test_a_fact_that_matches_is_sent(tmp_path):
    api, provider = build(tmp_path)
    api.post(
        "/knowledge",
        json={"title": "फी", "body": "व्यवहाराची फी चेनवर ठरते", "source": "tazvera/chain @ 1"},
    )

    api.post("/chat", json={"message": "व्यवहाराची फी किती आहे?"})

    assert any("व्यवहाराची फी" in context for context in provider.contexts)


def test_a_memory_that_does_not_match_is_not_sent(tmp_path):
    api, provider = build(tmp_path)
    api.post("/memory", json={"content": "माझं गाव नाशिक आहे", "user_consent": True})

    api.post("/chat", json={"message": "आज हवामान कसं आहे?"})

    assert all("नाशिक" not in context for context in provider.contexts)
