
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["project"] == "Tazvera AI Companion"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_chat_empty_message():
    response = client.post(
        "/chat",
        json={"message": ""}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "empty_message"


def test_chat_whitespace_message():
    response = client.post(
        "/chat",
        json={"message": "   "}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "empty_message"


def test_chat_valid_message():
    response = client.post(
        "/chat",
        json={"message": "नमस्कार"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "brain_not_connected"


def test_chat_missing_message():
    response = client.post("/chat", json={})
    assert response.status_code == 422
