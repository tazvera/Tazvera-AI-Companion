"""HTTP API coverage for encrypted long-term event memory."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path, key=None, enabled=True):
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "knowledge.json"),
                ecosystem_seed=False,
                memory_enabled=enabled,
                memory_encryption_key=key or Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
            )
        )
    )


def test_event_api_requires_explicit_consent(tmp_path):
    api = client(tmp_path)
    response = api.post("/events", json={"summary": "Graduation day"})
    assert response.status_code == 403
    assert api.get("/events").json() == []


def test_event_api_saves_and_recalls_searchable_encrypted_event(tmp_path):
    api = client(tmp_path)
    created = api.post(
        "/events",
        json={
            "summary": "Pune family trip",
            "detail": "Visited Shaniwar Wada",
            "language": "mr",
            "occurred_at": "2024-12-01T10:00:00+05:30",
            "user_consent": True,
        },
    )
    assert created.status_code == 201
    assert created.json()["summary"] == "Pune family trip"

    recalled = api.get("/events", params={"q": "Pune Shaniwar", "limit": 5})
    assert recalled.status_code == 200
    assert [event["id"] for event in recalled.json()] == [created.json()["id"]]
    assert recalled.json()[0]["detail"] == "Visited Shaniwar Wada"


def test_event_api_rejects_invalid_date(tmp_path):
    api = client(tmp_path)
    response = api.post(
        "/events",
        json={"summary": "Invalid date", "occurred_at": "2026-02-30", "user_consent": True},
    )
    assert response.status_code == 422


def test_event_api_deletes_one_and_wipes_remaining_events(tmp_path):
    api = client(tmp_path)
    first = api.post("/events", json={"summary": "First event", "user_consent": True}).json()
    api.post("/events", json={"summary": "Second event", "user_consent": True})

    assert api.delete(f"/events/{first['id']}").json() == {"deleted": True}
    assert api.delete("/events/unknown").status_code == 404
    assert api.delete("/events").json() == {"wiped_count": 1}
    assert api.get("/events").json() == []


def test_event_api_is_unavailable_when_memory_is_disabled(tmp_path):
    api = client(tmp_path, enabled=False)
    assert api.get("/events").status_code == 503
    assert api.post(
        "/events", json={"summary": "Should not persist", "user_consent": True}
    ).status_code == 503
