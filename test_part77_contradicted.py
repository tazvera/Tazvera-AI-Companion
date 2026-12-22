"""Part 77: the trail says when a fact went because another contradicted it."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_a_contradicted_rejection_is_named_as_such(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    first = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    second = store.add(title="fees: फी", body="फी 12 आहे", source="b @ 2", origin="shipped")

    store.reject(first.id, "जुनी आहे", contradicted_with=second.id)

    line = store.audit()[0]
    assert line["action"] == "reject_contradicted"
    assert second.id in line["detail"]
    assert "जुनी आहे" in line["detail"]


def test_an_ordinary_rejection_stays_ordinary(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")

    store.reject(entry.id, "चूक")

    assert store.audit()[0]["action"] == "reject"


def test_the_route_accepts_the_contradicting_fact(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 12 आहे", "source": "b @ 2"})
    entries = api.get("/knowledge").json()["entries"]
    older = [entry for entry in entries if "10" in entry["body"]][0]
    newer = [entry for entry in entries if "12" in entry["body"]][0]

    api.post(
        f"/knowledge/item/{older['id']}/reject",
        json={"reason": "नवीन नोंद बरोबर आहे", "contradicted_with": newer["id"]},
    )

    line = api.get("/knowledge/audit").json()["changes"][0]
    assert line["action"] == "reject_contradicted"
    assert newer["id"] in line["detail"]
