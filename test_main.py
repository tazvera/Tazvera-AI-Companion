
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200


def test_health():
    response = client.get("/health")
    assert response.status_code == 200


def test_chat_empty_message():
    response = client.post(
        "/chat",
        json={"message": ""}
    )
    assert response.status_code == 200


def test_chat_valid_message():
    response = client.post(
        "/chat",
        json={"message": "नमस्कार"}
    )
    assert response.status_code == 200
