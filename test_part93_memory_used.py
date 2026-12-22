"""Part 93: the answer says which memories it used."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Echo:
    name = "echo"

    def generate(self, message, language, context=""):
        return "ठीक आहे, लक्षात आहे."


def client(tmp_path):
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
            ),
            provider=Echo(),
        )
    )


def test_the_answer_names_the_memory_it_used(tmp_path):
    api = client(tmp_path)
    api.post(
        "/memory",
        json={
            "content": "माझं गाव नाशिक आहे आणि मी तिथे राहतो",
            "category": "family",
            "user_consent": True,
        },
    )

    body = api.post(
        "/chat", json={"message": "माझं गाव कुठे आहे हे आठवतंय का तुला?", "language": "mr"}
    ).json()

    assert body["memory_used"], "an answer that used a memory must name it"
    assert body["memory_used"][0]["category"] == "family"
    assert body["memory_used"][0]["id"]


def test_the_words_are_not_copied_into_the_response(tmp_path):
    api = client(tmp_path)
    api.post(
        "/memory",
        json={"content": "माझा फोन नंबर खाजगी आहे बरं", "user_consent": True},
    )

    body = api.post("/chat", json={"message": "माझा फोन नंबर काय आहे सांग", "language": "mr"}).json()

    assert "खाजगी" not in str(body["memory_used"])


def test_an_answer_with_no_memory_names_none(tmp_path):
    api = client(tmp_path)

    body = api.post("/chat", json={"message": "आज हवामान कसं आहे सांगा", "language": "mr"}).json()

    assert body["memory_used"] == []
