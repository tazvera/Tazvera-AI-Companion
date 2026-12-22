"""Part 76: the trail survives a restart, and the proof is a second app."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def build(tmp_path):
    """A fresh app on the same paths, as if the machine had just started."""
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_trail_is_read_after_a_new_store(tmp_path):
    first = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = first.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    first.reject(entry.id, "चूक")

    second = KnowledgeBase(path=str(tmp_path / "k.json"))

    actions = [line["action"] for line in second.audit()]
    assert actions == ["reject", "add"]


def test_the_trail_is_read_after_a_new_app(tmp_path):
    api = build(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})

    restarted = build(tmp_path)
    body = restarted.get("/knowledge/audit").json()

    assert body["count"] == 1
    assert body["changes"][0]["action"] == "add"


def test_the_facts_and_the_trail_agree_after_a_restart(tmp_path):
    api = build(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]
    api.post(f"/knowledge/item/{entry_id}/reject", json={"reason": "चूक"})

    restarted = build(tmp_path)

    assert restarted.get("/knowledge").json()["entries"][0]["rejected"] is True
    assert restarted.get("/knowledge/audit").json()["changes"][0]["action"] == "reject"


def test_a_corrupt_trail_does_not_stop_the_start(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.history_path.write_text("{not a list", encoding="utf-8")

    assert store.audit() == []
