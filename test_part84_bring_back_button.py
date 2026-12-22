"""Part 84: the drawer offers "bring back" on each older version."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_button_is_next_to_each_version(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "bringBack" in page
    assert 'textContent = "Bring back"' in page
    assert "old.appendChild(bringBack)" in page


def test_it_calls_the_restore_version_route(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "/restore-version/" in page
    assert "Make this the current sentence" in page


def test_it_reloads_the_facts_and_the_trail(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "loadKnowledge(); loadAudit();" in page


def test_the_route_still_works(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]

    from knowledge_base import KnowledgeBase

    KnowledgeBase(path=str(tmp_path / "k.json")).correct(
        entry_id, title="fees: फी", body="फी 12 आहे"
    )

    body = client(tmp_path).post(
        f"/knowledge/item/{entry_id}/restore-version/{entry_id}%23v1"
    ).json()

    assert body["sentence"] == "फी 10 आहे"
