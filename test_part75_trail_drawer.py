"""Part 75: the drawer shows the trail, newest first."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_section_is_in_the_drawer(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'id="auditPanel"' in page
    assert "What changed, newest first" in page


def test_it_reads_the_audit_route(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "loadAudit" in page
    assert "/knowledge/audit" in page


def test_it_says_the_words_are_not_copied(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "not copied here" in page


def test_the_route_returns_newest_first(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "a: एक", "body": "पहिलं", "source": "a @ 1"})
    api.post("/knowledge", json={"title": "b: दोन", "body": "दुसरं", "source": "a @ 2"})

    changes = api.get("/knowledge/audit").json()["changes"]

    assert [line["detail"] for line in changes] == ["b: दोन", "a: एक"]
