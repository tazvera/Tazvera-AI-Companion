"""Part 82: opening a fact in the drawer shows its older sentences."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_drawer_can_open_a_fact(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "function openFact" in page
    assert "Open this fact" in page


def test_it_shows_the_older_sentences(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "body.versions" in page
    assert '"now: "' in page
    assert "no earlier version" in page


def test_the_style_exists(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert ".versions" in page
    assert ".versions .old" in page


def test_the_route_returns_what_the_drawer_needs(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]

    body = api.get(f"/knowledge/item/{entry_id}").json()

    assert body["sentence"] == "फी 10 आहे"
    assert body["versions"] == []
