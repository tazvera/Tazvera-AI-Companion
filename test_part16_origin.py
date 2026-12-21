"""Part 16: what the person told is never mixed with what shipped."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def test_a_fact_somebody_told_is_marked_as_told():
    store = KnowledgeBase(path="/tmp/part16.json")
    entry = store.add(title="माझं गाव", body="नाशिक", source="मी सांगितलं")

    assert entry.origin == "person"


def test_a_shipped_fact_is_marked_as_shipped():
    store = KnowledgeBase(path="/tmp/part16b.json")
    entry = store.add(title="फी", body="चेनवर ठरते", source="tazvera/chain @ 1", origin="shipped")

    assert entry.origin == "shipped"


def test_the_context_keeps_the_two_apart():
    store = KnowledgeBase(path="/tmp/part16c.json")
    store.add(title="माझं गाव नाशिक", body="मी नाशिकमध्ये राहतो", source="मी सांगितलं")
    store.add(title="गाव आणि चेन फी", body="फी चेनवर ठरते", source="tazvera/chain @ 1", origin="shipped")

    context = store.as_context("नाशिक गाव फी चेन", limit=5)

    assert "[What the person told you]" in context
    assert "[Shipped facts, each with its source]" in context


def test_the_route_returns_the_origin(tmp_path):
    client = TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )
    client.post("/knowledge", json={"title": "माझं गाव", "body": "नाशिक", "source": "मी सांगितलं"})

    body = client.get("/knowledge").json()
    entries = body if isinstance(body, list) else body.get("entries", body.get("knowledge", []))

    assert entries[0]["origin"] == "person"
