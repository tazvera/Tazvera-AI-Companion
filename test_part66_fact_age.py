"""Part 66: the drawer says how old the facts behind an answer are."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_section_is_in_the_drawer(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'id="factsAgePanel"' in page
    assert "How fresh the facts are" in page


def test_the_section_reads_the_dates(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "loadFactAge" in page
    assert "checked_at" in page


def test_a_fact_carries_its_date_to_the_page(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})

    entries = api.get("/knowledge").json()["entries"]

    assert entries[0]["checked_at"]


def test_no_dates_is_said_plainly(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "no fact carries a date yet" in page
