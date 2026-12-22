"""Part 87: how full the store is, said in both places."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_usage_counts_what_is_there(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="a: एक", body="पहिलं", source="a @ 1", origin="shipped")

    usage = store.usage()

    assert usage["used"] == 1
    assert usage["free"] == usage["limit"] - 1
    assert usage["percent"] > 0


def test_capabilities_says_it(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "a: एक", "body": "पहिलं", "source": "a @ 1"})

    knowledge = api.get("/capabilities").json()["knowledge"]

    assert knowledge["used"] == 1
    assert knowledge["limit"] > 0


def test_the_chain_page_says_it(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "a: एक", "body": "पहिलं", "source": "a @ 1"})

    page = api.get("/chain").text

    assert "facts (" in page
    assert "places left" in page


def test_the_drawer_reads_it(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "of \" + store.limit" in page or "store.used" in page
