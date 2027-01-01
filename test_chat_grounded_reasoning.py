"""Chat integration tests for multi-step, fact-grounded answers."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Recorder:
    name = "recorder"

    def __init__(self):
        self.calls = []

    def generate(self, message, language, context=""):
        self.calls.append((message, language, context))
        return "The model was used."


def make_client(tmp_path):
    provider = Recorder()
    app = create_app(
        Settings(
            knowledge_path=str(tmp_path / "knowledge.json"),
            ecosystem_seed=False,
        ),
        provider=provider,
    )
    app.state.knowledge.add(
        "Orion launch date",
        "Orion launched on 2026-06-01.",
        source="orion-project-record",
        language="en",
    )
    app.state.knowledge.add(
        "Who maintains Orion",
        "The Tazvera engineering team maintains Orion.",
        source="orion-project-record",
        language="en",
    )
    return TestClient(app), provider


def test_multi_part_chat_uses_fact_bodies_without_calling_model(tmp_path):
    client, provider = make_client(tmp_path)

    response = client.post(
        "/chat",
        json={
            "message": "What is Orion launch date? Who maintains Orion?",
            "language": "en",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert "Orion launched on 2026-06-01." in body["reply"]
    assert "The Tazvera engineering team maintains Orion." in body["reply"]
    assert body["grounding"]["status"] == "grounded"
    assert len(body["sources"]) == 2
    assert len(body["reasoning_steps"]) == 2
    assert provider.calls == []


def test_multi_part_chat_names_missing_fact_instead_of_guessing(tmp_path):
    client, provider = make_client(tmp_path)

    response = client.post(
        "/chat",
        json={
            "message": "What is Orion launch date? Who founded Orion?",
            "language": "en",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert "Orion launched on 2026-06-01." in body["reply"]
    assert "do not have a checked fact" in body["reply"].lower()
    assert body["grounding"]["status"] == "partial"
    assert len(body["sources"]) == 1
    assert provider.calls == []
