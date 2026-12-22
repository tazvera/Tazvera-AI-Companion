"""Part 74: a small trail of what changed, in which fact, and when."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_every_change_leaves_a_line(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.reject(entry.id, "चूक")
    store.restore(entry.id)

    actions = [line["action"] for line in store.audit()]

    assert actions == ["restore", "reject", "add"]


def test_the_line_says_when_and_who(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")

    line = store.audit()[0]

    assert line["at"]
    assert line["actor"] == "person"
    assert line["entry_id"]


def test_no_fact_text_is_copied_into_the_trail(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="fees: फी", body="गुप्त वाक्य आहे", source="a @ 1", origin="shipped")

    assert "गुप्त वाक्य" not in str(store.audit())


def test_the_route_returns_the_trail(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})

    body = api.get("/knowledge/audit").json()

    assert body["count"] == 1
    assert body["changes"][0]["action"] == "add"
