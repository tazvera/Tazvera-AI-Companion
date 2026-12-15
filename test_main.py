from fastapi.testclient import TestClient

from main import (
    APP_VERSION,
    MAX_MESSAGE_LENGTH,
    app,
    create_app,
    resolve_language,
)

client = TestClient(app)


# --- existing behaviour (unchanged) ---------------------------------------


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
    # Explicit language avoids confirmation path; tests the happy path reply.
    response = client.post(
        "/chat",
        json={"message": "नमस्कार", "language": "mr"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "brain_not_connected"
    assert body["language"] == "mr"
    assert body["requires_language_confirmation"] is False


def test_chat_missing_message():
    response = client.post("/chat", json={})
    assert response.status_code == 422


# --- root and health -------------------------------------------------------


def test_root_reports_app_version():
    body = client.get("/").json()
    assert body["version"] == APP_VERSION
    assert body["status"] == "running"


def test_health_reports_brain_not_connected():
    body = client.get("/health").json()
    assert body["brain"] == "not_connected"
    assert body["version"] == APP_VERSION


def test_health_reports_feature_flags_as_disabled_by_default():
    body = client.get("/health").json()
    assert body["ai_provider"] == "none"
    assert body["memory_enabled"] is False
    assert body["voice_enabled"] is False


# --- request validation ----------------------------------------------------


def test_chat_rejects_oversized_message():
    response = client.post(
        "/chat",
        json={"message": "a" * (MAX_MESSAGE_LENGTH + 1)},
    )
    assert response.status_code == 422


def test_chat_accepts_message_at_the_limit():
    response = client.post(
        "/chat",
        json={"message": "a" * MAX_MESSAGE_LENGTH},
    )
    assert response.status_code == 200


def test_chat_rejects_unsupported_language():
    response = client.post(
        "/chat",
        json={"message": "hello", "language": "klingon"},
    )
    assert response.status_code == 422


def test_chat_rejects_non_string_message():
    response = client.post("/chat", json={"message": 12345})
    assert response.status_code == 422


def test_unsupported_language_never_produces_a_successful_response():
    response = client.post(
        "/chat",
        json={"message": "hello", "language": "klingon"},
    )

    assert response.status_code == 422
    assert "reply" not in response.json()


# --- language handling -----------------------------------------------------


def test_chat_replies_in_requested_marathi():
    body = client.post(
        "/chat",
        json={"message": "नमस्कार", "language": "mr"},
    ).json()
    assert body["language"] == "mr"
    assert "Tazvera AI Companion" in body["reply"]


def test_chat_replies_in_requested_hindi():
    body = client.post(
        "/chat",
        json={"message": "नमस्ते", "language": "hi"},
    ).json()
    assert body["language"] == "hi"
    assert "मैं Tazvera AI Companion" in body["reply"]


def test_chat_replies_in_requested_english():
    body = client.post(
        "/chat",
        json={"message": "hello", "language": "en"},
    ).json()
    assert body["language"] == "en"
    assert "Hello! I am Tazvera AI Companion" in body["reply"]


def test_empty_message_reply_matches_requested_language():
    body = client.post(
        "/chat",
        json={"message": "", "language": "en"},
    ).json()
    assert body["status"] == "empty_message"
    assert body["reply"] == "Please write your message."


def test_empty_message_with_auto_language_uses_default_language():
    body = client.post("/chat", json={"message": ""}).json()
    assert body["status"] == "empty_message"
    assert body["language"] == "mr"


def test_resolve_language_keeps_explicit_language():
    assert resolve_language("hi", "hello") == "hi"
    assert resolve_language("en", "नमस्कार") == "en"


def test_resolve_language_auto_detects_devanagari():
    assert resolve_language("auto", "नमस्कार") == "mr"


def test_resolve_language_auto_falls_back_to_english():
    assert resolve_language("auto", "hello") == "en"


def test_resolve_language_auto_with_empty_message_is_default():
    assert resolve_language("auto", "") == "en"


# --- application factory ---------------------------------------------------


def test_create_app_returns_independent_instances():
    first = create_app()
    second = create_app()

    assert first is not second
    assert first.state.settings == second.state.settings


def test_create_app_registers_expected_routes():
    paths = {route.path for route in create_app().routes}

    assert {"/", "/health", "/chat"} <= paths


def test_chat_does_not_expose_api_key(monkeypatch):
    monkeypatch.setenv("AI_API_KEY", "private-test-secret")

    local_client = TestClient(create_app())

    assert "private-test-secret" not in local_client.get("/health").text
    assert "private-test-secret" not in local_client.post(
        "/chat",
        json={"message": "hello"},
    ).text
