"""Part 70: a wrong fact can be rejected, and stays on the record."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_a_rejected_fact_is_kept_but_not_used(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")

    store.reject(entry.id, "चुकीची आहे")

    assert store.all()[0].rejected is True
    assert store.all()[0].rejected_reason == "चुकीची आहे"
    assert store.search("फी", limit=3) == []


def test_the_route_rejects_and_says_why(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]

    body = api.post(
        f"/knowledge/item/{entry_id}/reject", json={"reason": "आता फी बदलली आहे"}
    ).json()

    assert body["rejected"] is True
    assert body["reason"] == "आता फी बदलली आहे"


def test_an_unknown_fact_cannot_be_rejected(tmp_path):
    assert client(tmp_path).post("/knowledge/item/nope/reject", json={}).status_code == 404


def test_a_rejected_fact_is_not_sent_to_the_model(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]
    api.post(f"/knowledge/item/{entry_id}/reject", json={"reason": "चूक"})

    context = api.get("/knowledge", params={"query": "फी"}).json()

    assert context["count"] == 0
