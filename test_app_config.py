
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def test_app_loads_settings_from_environment(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "none")
    monkeypatch.setenv("MEMORY_ENABLED", "false")
    monkeypatch.setenv("VOICE_ENABLED", "false")

    app = create_app()

    assert app.state.settings.ai_provider == "none"
    assert app.state.settings.memory_enabled is False
    assert app.state.settings.voice_enabled is False


def test_app_accepts_explicit_settings():
    settings = Settings(
        ai_provider="test-provider",
        ai_api_key="test-secret",
        ai_model="test-model",
        memory_enabled=True,
        voice_enabled=True,
    )

    app = create_app(settings)

    assert app.state.settings is settings


def test_health_does_not_expose_api_key():
    settings = Settings(ai_api_key="private-test-secret")
    app = create_app(settings)

    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert "private-test-secret" not in response.text
