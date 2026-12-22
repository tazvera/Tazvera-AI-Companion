"""Part 80: a fact keeps its id when its words change."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_id_survives_a_correction(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")

    corrected = store.correct(entry.id, title="fees: फी", body="फी 12 आहे")

    assert corrected.id == entry.id


def test_the_old_version_is_kept_under_its_own_id(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.correct(entry.id, title="fees: फी", body="फी 12 आहे")

    bodies = {item.id: item.body for item in store.all()}

    assert bodies[entry.id] == "फी 12 आहे"
    assert "फी 10 आहे" in bodies.values()


def test_a_saved_link_still_opens_the_fact(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]

    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.correct(entry_id, title="fees: फी", body="फी 12 आहे")

    # The same link, opened by an app that started after the correction.
    opened = client(tmp_path).get(f"/knowledge/item/{entry_id}").json()

    assert opened["sentence"] == "फी 12 आहे"


def test_only_the_new_version_is_used_to_answer(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.correct(entry.id, title="fees: फी", body="फी 12 आहे")

    context = store.as_context("फी किती आहे", limit=3)

    assert "फी 12 आहे" in context
    assert "फी 10 आहे" not in context
