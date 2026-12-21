"""Part 34: empty topics are named in every door that reports state."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path, seed=False):
    return TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=seed)
        )
    )


def test_capabilities_name_the_empty_topics(tmp_path):
    body = client(tmp_path).get("/capabilities").json()

    assert body["ecosystem"]["complete"] is False
    assert "fees" in body["ecosystem"]["missing"]
    assert body["ecosystem"]["documented"] == []


def test_a_topic_with_a_fact_is_no_longer_missing(tmp_path):
    api = client(tmp_path)
    api.post(
        "/knowledge",
        json={
            "title": "fees: what a transfer costs",
            "body": "फी चेनवर ठरते आणि व्यवहाराच्या वेळी दिसते.",
            "source": "tazvera/chain @ ec5e3c0",
        },
    )

    body = api.get("/capabilities").json()

    assert "fees" in body["ecosystem"]["documented"]
    assert "fees" not in body["ecosystem"]["missing"]
