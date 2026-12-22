"""Part 83: an older version can be brought back as the current one."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_bringing_back_an_older_sentence_makes_it_current(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.correct(entry.id, title="fees: फी", body="फी 12 आहे")

    store.restore_version(entry.id, f"{entry.id}#v1")

    assert store.all()[0].body == "फी 10 आहे"


def test_nothing_is_thrown_away_by_bringing_one_back(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.correct(entry.id, title="fees: फी", body="फी 12 आहे")
    store.restore_version(entry.id, f"{entry.id}#v1")

    sentences = {item.body for item in store.all()}

    assert "फी 10 आहे" in sentences
    assert "फी 12 आहे" in sentences


def test_the_route_brings_it_back(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.correct(entry_id, title="fees: फी", body="फी 12 आहे")

    body = client(tmp_path).post(
        f"/knowledge/item/{entry_id}/restore-version/{entry_id}%23v1"
    ).json()

    assert body["sentence"] == "फी 10 आहे"


def test_an_unknown_version_is_refused(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]

    assert api.post(f"/knowledge/item/{entry_id}/restore-version/{entry_id}%23v9").status_code == 404
