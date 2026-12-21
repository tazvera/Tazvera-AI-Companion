"""Part 13: a memory can be corrected, not only deleted."""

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


def test_a_memory_is_corrected_in_place(tmp_path):
    api = client(tmp_path)
    api.post("/memory", json={"content": "माझं गाव नाशिक आहे", "user_consent": True})
    memory_id = api.get("/memory").json()[0]["id"]

    response = api.patch(f"/memory/{memory_id}", json={"content": "माझं गाव पुणे आहे"})

    assert response.status_code == 200
    memories = api.get("/memory").json()
    assert [m["content"] for m in memories] == ["माझं गाव पुणे आहे"]
    assert memories[0]["id"] == memory_id, "the id and the date must survive an edit"


def test_an_unknown_memory_is_refused(tmp_path):
    response = client(tmp_path).patch("/memory/nope", json={"content": "काहीतरी"})

    assert response.status_code == 404


def test_an_empty_correction_is_refused(tmp_path):
    api = client(tmp_path)
    api.post("/memory", json={"content": "माझं गाव नाशिक आहे", "user_consent": True})
    memory_id = api.get("/memory").json()[0]["id"]

    response = api.patch(f"/memory/{memory_id}", json={"content": "   "})

    assert response.status_code in (422, 400)
