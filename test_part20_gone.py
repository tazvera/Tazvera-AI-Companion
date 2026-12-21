"""Part 20: a deleted memory cannot be found again by any route."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app

SECRET = "माझं गाव नाशिक आहे आणि माझा फोन नंबर खाजगी आहे"


class Recorder:
    name = "recorder"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        self.contexts.append(context)
        return "ठीक आहे."


def build(tmp_path):
    provider = Recorder()
    app = create_app(
        Settings(
            knowledge_path=str(tmp_path / "k.json"),
            ecosystem_seed=False,
            memory_enabled=True,
            memory_encryption_key=Fernet.generate_key().decode(),
            memory_db_path=str(tmp_path / "memory.db"),
        ),
        provider=provider,
    )
    return TestClient(app), provider


def test_after_deleting_it_is_gone_from_every_route(tmp_path):
    api, provider = build(tmp_path)
    api.post("/memory", json={"content": SECRET, "user_consent": True})
    memory_id = api.get("/memory").json()[0]["id"]

    assert api.delete(f"/memory/{memory_id}").status_code == 200

    # the list
    assert api.get("/memory").json() == []
    # the export
    assert "नाशिक" not in api.get("/export?format=text").text
    # and the next answer is written without it
    api.post("/chat", json={"message": "माझं गाव कुठे आहे?"})
    assert all("नाशिक" not in context for context in provider.contexts)


def test_a_deleted_memory_cannot_be_edited_back(tmp_path):
    api, _ = build(tmp_path)
    api.post("/memory", json={"content": SECRET, "user_consent": True})
    memory_id = api.get("/memory").json()[0]["id"]
    api.delete(f"/memory/{memory_id}")

    assert api.patch(f"/memory/{memory_id}", json={"content": "पुन्हा"}).status_code == 404
