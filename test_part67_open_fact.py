"""Part 67: a fact can be opened, and it shows the sentence it came from."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_opening_a_fact_shows_the_sentence_and_its_place(tmp_path):
    api = client(tmp_path)
    api.post(
        "/knowledge",
        json={
            "title": "fees: फी",
            "body": "व्यवहाराची फी चेनवर ठरते आणि ती प्रोटोटाइपमध्ये 1000 utzv आहे.",
            "source": "tazvera/chain README.md @ ec5e3c0",
        },
    )
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]

    body = api.get(f"/knowledge/item/{entry_id}").json()

    assert body["sentence"].startswith("व्यवहाराची फी")
    assert body["where_it_came_from"].startswith("tazvera/chain")
    assert body["checked_at"]


def test_an_unknown_fact_answers_404(tmp_path):
    assert client(tmp_path).get("/knowledge/item/nope").status_code == 404


def test_a_corrected_fact_says_what_replaced_it(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]

    body = api.get(f"/knowledge/item/{entry_id}").json()

    assert "replaced_by" in body
