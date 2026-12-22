"""Part 86: the fact store has a ceiling, and says so politely."""

import pytest
from fastapi.testclient import TestClient

import knowledge_base
from config import Settings
from knowledge_base import KnowledgeBase, KnowledgeError
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_ceiling_is_a_generous_number():
    assert 1000 <= knowledge_base.MAX_ENTRIES <= 20000


def test_the_store_refuses_when_it_is_full(tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge_base, "MAX_ENTRIES", 2)
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="a: एक", body="पहिलं", source="a @ 1", origin="shipped")
    store.add(title="b: दोन", body="दुसरं", source="a @ 2", origin="shipped")

    with pytest.raises(KnowledgeError, match="full"):
        store.add(title="c: तीन", body="तिसरं", source="a @ 3", origin="shipped")


def test_the_message_says_what_to_do(tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge_base, "MAX_ENTRIES", 1)
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="a: एक", body="पहिलं", source="a @ 1", origin="shipped")

    with pytest.raises(KnowledgeError) as error:
        store.add(title="b: दोन", body="दुसरं", source="a @ 2", origin="shipped")

    assert "Reject or delete" in str(error.value)


def test_the_route_refuses_politely(tmp_path, monkeypatch):
    api = client(tmp_path)
    monkeypatch.setattr(knowledge_base, "MAX_ENTRIES", 1)
    api.post("/knowledge", json={"title": "a: एक", "body": "पहिलं", "source": "a @ 1"})

    response = api.post("/knowledge", json={"title": "b: दोन", "body": "दुसरं", "source": "a @ 2"})

    assert response.status_code == 422
    assert "full" in response.json()["detail"]


def test_room_returns_after_a_delete(tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge_base, "MAX_ENTRIES", 1)
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    first = store.add(title="a: एक", body="पहिलं", source="a @ 1", origin="shipped")
    store.delete(first.id)

    second = store.add(title="b: दोन", body="दुसरं", source="a @ 2", origin="shipped")

    assert second.id
