"""Part 17: the export can be read by a person, not only by a program."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
            )
        )
    )


def test_the_text_export_names_everything(tmp_path):
    api = client(tmp_path)
    api.post("/memory", json={"content": "माझं गाव नाशिक आहे", "user_consent": True})
    api.post("/knowledge", json={"title": "गाव", "body": "नाशिक", "source": "मी सांगितलं"})

    response = api.get("/export?format=text")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    body = response.text
    assert "Memories: 1" in body
    assert "माझं गाव नाशिक आहे" in body
    assert "Facts: 1" in body
    assert "source: मी सांगितलं" in body


def test_json_is_still_the_default(tmp_path):
    body = client(tmp_path).get("/export").json()

    assert "memories" in body and "counts" in body
