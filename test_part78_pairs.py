"""Part 78: the drawer shows the disagreeing pair and keeps one in a press."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_section_is_in_the_drawer(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'id="pairsPanel"' in page
    assert "Facts that disagree" in page


def test_it_reads_the_contradictions_route(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "loadPairs" in page
    assert "/knowledge/contradictions" in page


def test_keeping_one_rejects_the_other_with_the_reason(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'textContent = "Keep "' in page
    assert "contradicted_with" in page
    assert "disagrees with the kept fact" in page


def test_the_route_still_finds_the_pair(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 12 आहे", "source": "b @ 2"})

    pairs = api.get("/knowledge/contradictions").json()["pairs"]

    assert len(pairs) == 1
