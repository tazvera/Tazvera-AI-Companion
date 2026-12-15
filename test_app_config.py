from fastapi.testclient import TestClient

from cryptography.fernet import Fernet

from brain import NullProvider
from config import Settings
from main import create_app


# --- tests introduced in PR #3 (unchanged) ---------------------------------


def test_app_loads_settings_from_environment(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "none")
    monkeypatch.setenv("MEMORY_ENABLED", "false")
    monkeypatch.setenv("VOICE_ENABLED", "false")

    app = create_app()

    assert app.state.settings.ai_provider == "none"
    assert app.state.settings.memory_enabled is False
    assert app.state.settings.voice_enabled is False


def test_app_accepts_explicit_settings(tmp_path):
    settings = Settings(
        ai_provider="test-provider",
        ai_api_key="test-secret",
        ai_model="test-model",
        memory_enabled=True,
        memory_encryption_key=Fernet.generate_key().decode(),
        memory_db_path=str(tmp_path / "memory.db"),
        voice_enabled=True,
    )

    app = create_app(settings, provider=NullProvider())

    assert app.state.settings is settings


def test_health_does_not_expose_api_key():
    settings = Settings(ai_api_key="private-test-secret")
    app = create_app(settings, provider=NullProvider())

    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert "private-test-secret" not in response.text


# --- additional coverage ---------------------------------------------------


def test_app_uses_safe_defaults_when_environment_is_empty(monkeypatch):
    for name in ("AI_PROVIDER", "AI_API_KEY", "AI_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("MEMORY_ENABLED", raising=False)
    monkeypatch.delenv("VOICE_ENABLED", raising=False)

    app = create_app()

    assert app.state.settings.ai_provider == "none"
    assert app.state.settings.ai_api_key == ""
    assert app.state.settings.memory_enabled is False
    assert app.state.settings.voice_enabled is False


def test_explicit_settings_win_over_environment(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "from-environment")

    app = create_app(
        Settings(ai_provider="explicit-provider"), provider=NullProvider()
    )

    assert app.state.settings.ai_provider == "explicit-provider"


def test_health_reports_configured_provider_and_flags(tmp_path):
    settings = Settings(
        ai_provider="test-provider",
        memory_enabled=True,
        memory_encryption_key=Fernet.generate_key().decode(),
        memory_db_path=str(tmp_path / "memory.db"),
        voice_enabled=True,
    )
    app = create_app(settings, provider=NullProvider())

    body = TestClient(app).get("/health").json()

    assert body["ai_provider"] == "test-provider"
    assert body["memory_enabled"] is True
    assert body["voice_enabled"] is True
    assert body["brain"] == "not_connected"


def test_chat_endpoint_uses_the_settings_passed_to_the_app():
    settings = Settings(ai_provider="test-provider")
    client = TestClient(create_app(settings, provider=NullProvider()))

    response = client.post("/chat", json={"message": "नमस्कार"})

    assert response.status_code == 200
    assert response.json()["status"] == "brain_not_connected"


def test_app_state_never_contains_an_unused_global_settings_object():
    first = create_app(Settings(ai_provider="first"), provider=NullProvider())
    second = create_app(Settings(ai_provider="second"), provider=NullProvider())

    assert first.state.settings.ai_provider == "first"
    assert second.state.settings.ai_provider == "second"
