"""Part 81: opening a fact shows the versions it went through."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_history_is_listed_oldest_first(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.correct(entry.id, title="fees: फी", body="फी 12 आहे")
    store.correct(entry.id, title="fees: फी", body="फी 14 आहे")

    api = client(tmp_path)
    body = api.get(f"/knowledge/item/{entry.id}").json()

    assert body["sentence"] == "फी 14 आहे"
    assert [version["sentence"] for version in body["versions"]] == [
        "फी 10 आहे",
        "फी 12 आहे",
    ]


def test_a_fact_never_corrected_has_no_versions(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]

    assert api.get(f"/knowledge/item/{entry_id}").json()["versions"] == []
