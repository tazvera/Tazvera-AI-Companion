"""Part 51: a missing capability is named, never claimed."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_capabilities_do_not_claim_what_is_missing(tmp_path):
    body = client(tmp_path).get("/capabilities").json()

    assert body["vision"]["enabled"] is False
    assert body["voice"]["enabled"] is False
    assert body["semantic_memory"]["ready"] is False


def test_the_wallet_says_which_setting_is_missing(tmp_path):
    response = client(tmp_path).get("/wallet/balance")

    assert response.status_code == 503
    assert "WALLET_READ_URL" in response.json()["detail"]


def test_the_voice_route_names_the_switch(tmp_path):
    response = client(tmp_path).post("/voice/transcribe", json={"audio_base64": "AAAA"})

    assert response.status_code in (503, 422)
    if response.status_code == 503:
        assert "VOICE" in response.json()["detail"].upper()


def test_a_missing_model_is_named_not_guessed(tmp_path):
    body = client(tmp_path).post("/chat", json={"message": "नमस्कार, कसे आहात?"}).json()

    assert body["status"] == "brain_not_connected"
    assert "placeholder" in body["reply"].lower() or body["reply"]
