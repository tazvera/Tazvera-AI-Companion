"""Part 40: no answer leans on a fact that cannot show where it came from."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


class Recorder:
    name = "recorder"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        self.contexts.append(context)
        return "ठीक आहे."


def test_every_fact_line_carries_a_source(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="fees: फी", body="फी 10 आहे", source="tazvera/chain @ aaa", origin="shipped")
    store.add(title="माझं गाव", body="नाशिक")

    context = store.as_context("फी आणि गाव", limit=5)

    fact_lines = [line for line in context.splitlines() if line.startswith("- ")]
    assert fact_lines
    assert all("(source:" in line for line in fact_lines), fact_lines


def test_a_fact_cannot_be_stored_without_provenance(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))

    entry = store.add(title="गाव", body="नाशिक")

    assert entry.source, "a stored fact must always say where it came from"


def test_the_model_never_sees_an_unsourced_fact(tmp_path):
    provider = Recorder()
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे"})
    api.post("/knowledge", json={"title": "fees: फी दुसरी", "body": "फी 12 आहे", "source": "a @ 1"})

    api.post("/chat", json={"message": "फी किती आहे हे सांगा आणि का बदलते ते सांगा"})

    sent = provider.contexts[0]
    for line in sent.splitlines():
        if line.startswith("- "):
            assert "source:" in line, line
