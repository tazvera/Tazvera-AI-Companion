"""Part 23: what is sent to a 4B model stays inside the budget."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app

BUDGET = 900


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
                context_budget_chars=BUDGET,
            ),
            provider=provider,
        )
    )
    return api, provider


def test_a_flood_of_facts_cannot_overrun_the_budget(tmp_path):
    api, provider = build(tmp_path)
    for number in range(40):
        api.post(
            "/knowledge",
            json={
                "title": f"व्यवहार {number}",
                "body": ("व्यवहाराची फी चेनवर ठरते. " * 12),
                "source": "tazvera/chain @ 1",
            },
        )
    for number in range(20):
        api.post(
            "/memory",
            json={"content": f"माझी आठवण क्रमांक {number} व्यवहाराबद्दल आहे", "user_consent": True},
        )

    api.post("/chat", json={"message": "व्यवहाराची फी किती आहे?"})

    assert provider.contexts, "the model was never called"
    assert len(provider.contexts[0]) <= BUDGET


def test_a_long_thread_cannot_overrun_the_budget(tmp_path):
    api, provider = build(tmp_path)

    for turn in range(30):
        api.post(
            "/chat",
            json={
                "message": f"मला व्यवहाराबद्दल माहिती हवी आहे आणि हा प्रश्न क्रमांक {turn} आहे " + ("हे सविस्तर सांगा " * 8),
                "session_id": "s1",
            },
        )

    assert provider.contexts
    assert len(provider.contexts[-1]) <= BUDGET
