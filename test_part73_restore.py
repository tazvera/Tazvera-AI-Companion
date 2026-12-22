"""Part 73: a rejection made by mistake can be undone."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_a_restored_fact_is_used_again(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.reject(entry.id, "चूक")

    store.restore(entry.id)

    assert store.all()[0].rejected is False
    assert store.all()[0].rejected_reason == ""
    assert store.search("फी", limit=3)


def test_the_route_restores(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]
    api.post(f"/knowledge/item/{entry_id}/reject", json={"reason": "चूक"})

    body = api.post(f"/knowledge/item/{entry_id}/restore").json()

    assert body["restored"] is True
    assert body["rejected"] is False


def test_an_unknown_fact_cannot_be_restored(tmp_path):
    assert client(tmp_path).post("/knowledge/item/nope/restore").status_code == 404


def test_the_drawer_offers_restore_only_on_rejected_facts(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "restoreBtn" in page
    assert '"/restore"' in page
    assert "if (entry.rejected) {" in page
