"""Part 68: an answer points at the fact it used."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Echo:
    name = "echo"

    def generate(self, message, language, context=""):
        return "फी चेनवर ठरते असे नोंदीत आहे."


def client(tmp_path):
    return TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Echo(),
        )
    )


def test_the_answer_names_the_fact_it_used(tmp_path):
    api = client(tmp_path)
    api.post(
        "/knowledge",
        json={"title": "fees: फी", "body": "व्यवहाराची फी चेनवर ठरते", "source": "tazvera/chain @ aaa"},
    )

    body = api.post(
        "/chat", json={"message": "व्यवहाराची फी कशी ठरते हे सांगा", "language": "mr"}
    ).json()

    assert body["sources"], "an answer that used a fact must name it"
    first = body["sources"][0]
    assert first["source"].startswith("tazvera/chain")
    assert first["href"] == f"/knowledge/item/{first['id']}"


def test_the_link_opens_the_fact(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी चेनवर ठरते", "source": "a @ 1"})
    body = api.post("/chat", json={"message": "फी कशी ठरते ते सांगा", "language": "mr"}).json()

    opened = api.get(body["sources"][0]["href"])

    assert opened.status_code == 200
    assert opened.json()["sentence"] == "फी चेनवर ठरते"


def test_an_answer_with_no_fact_names_none(tmp_path):
    api = client(tmp_path)

    body = api.post("/chat", json={"message": "आज हवामान कसं आहे हे सांगा", "language": "mr"}).json()

    assert body["sources"] == []
