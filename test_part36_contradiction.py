"""Part 36: two facts that disagree are shown, not silently averaged."""

from knowledge_base import KnowledgeBase
from contradictions import find


def test_two_facts_with_different_numbers_are_flagged(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="fees: फी", body="फी 10 आहे", source="tazvera/chain @ aaa", origin="shipped")
    store.add(title="fees: फी", body="फी 12 आहे", source="tazvera/wallet @ bbb", origin="shipped")

    pairs = find(store.all())

    assert len(pairs) == 1
    assert pairs[0]["first"]["numbers"] == ["10"]
    assert pairs[0]["second"]["numbers"] == ["12"]


def test_facts_that_agree_are_not_flagged(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="fees: फी", body="फी 10 आहे", source="tazvera/chain @ aaa", origin="shipped")
    store.add(title="fees: फी", body="फी 10 आहे", source="tazvera/wallet @ bbb", origin="shipped")

    assert find(store.all()) == []


def test_a_replaced_fact_is_not_flagged(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    old = store.add(title="fees: फी", body="फी 10 आहे", source="tazvera/chain @ aaa", origin="shipped")
    store.add(title="fees: फी", body="फी 12 आहे", source="tazvera/wallet @ bbb", origin="shipped")
    store.correct(old.id, title="fees: फी", body="फी 12 आहे")

    assert find(store.all()) == []


def test_the_route_says_nothing_is_guessed(tmp_path):
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    api = TestClient(create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False)))
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 12 आहे", "source": "b @ 2"})

    body = api.get("/knowledge/contradictions").json()

    assert body["count"] == 1
    assert "nothing is guessed" in body["note"]
