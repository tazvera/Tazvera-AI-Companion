import pytest
from fastapi.testclient import TestClient

from brain import BrainError, NullProvider, build_provider
from config import Settings
from main import create_app


class FakeProvider:
    """Records calls and returns a canned reply."""

    name = "fake"

    def __init__(self, reply: str = "fake reply") -> None:
        self.reply = reply
        self.calls: list[tuple[str, str]] = []
        self.contexts: list[str] = []

    def generate(
        self, message: str, language: str, context: str = ""
    ) -> str | None:
        self.calls.append((message, language))
        self.contexts.append(context)
        return self.reply


class FailingProvider:
    name = "failing"

    def __init__(self, secret: str = "sk-do-not-leak") -> None:
        self.secret = secret

    def generate(
        self, message: str, language: str, context: str = ""
    ) -> str | None:
        raise BrainError(f"upstream said: {self.secret}")


# --- provider selection ----------------------------------------------------


def test_default_provider_is_none():
    provider = build_provider(Settings())

    assert isinstance(provider, NullProvider)
    assert provider.name == "none"


def test_null_provider_returns_no_reply():
    assert NullProvider().generate("hello", "en") is None


def test_unsupported_provider_stops_startup():
    with pytest.raises(ValueError, match="openai"):
        build_provider(Settings(ai_provider="openai"))


def test_unsupported_provider_fails_the_app_construction():
    with pytest.raises(ValueError):
        create_app(Settings(ai_provider="openai"))


# --- chat through a provider ----------------------------------------------


def test_connected_provider_reply_is_returned():
    provider = FakeProvider("नमस्कार, मी तयार आहे.")
    client = TestClient(create_app(Settings(), provider=provider))

    body = client.post("/chat", json={"message": "नमस्कार"}).json()

    assert body["reply"] == "नमस्कार, मी तयार आहे."
    assert body["status"] == "ok"


def test_provider_receives_the_message_and_resolved_language(tmp_path):
    provider = FakeProvider()
    # No shipped facts and a fresh store: this test counts provider calls, and a
    # grounding retry would add one.
    client = TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False
            ),
            provider=provider,
        )
    )

    client.post("/chat", json={"message": "नमस्कार"})
    client.post("/chat", json={"message": "hello", "language": "en"})

    assert provider.calls == [("नमस्कार", "mr"), ("hello", "en")]


def test_provider_is_not_called_for_an_empty_message():
    provider = FakeProvider()
    client = TestClient(create_app(Settings(), provider=provider))

    body = client.post("/chat", json={"message": "   "}).json()

    assert body["status"] == "empty_message"
    assert provider.calls == []


def test_missing_provider_keeps_the_placeholder_reply():
    client = TestClient(create_app(Settings()))

    body = client.post("/chat", json={"message": "hello"}).json()

    assert body["status"] == "brain_not_connected"


# --- provider failures ----------------------------------------------------


def test_provider_failure_returns_503():
    client = TestClient(create_app(Settings(), provider=FailingProvider()))

    response = client.post("/chat", json={"message": "hello"})

    assert response.status_code == 503
    assert response.json()["detail"] == "AI provider unavailable"


def test_provider_failure_never_leaks_provider_details():
    client = TestClient(create_app(Settings(), provider=FailingProvider()))

    response = client.post("/chat", json={"message": "hello"})

    assert "sk-do-not-leak" not in response.text
    assert "upstream" not in response.text


# --- health ---------------------------------------------------------------


def test_health_reports_a_connected_brain():
    client = TestClient(create_app(Settings(), provider=FakeProvider()))

    assert client.get("/health").json()["brain"] == "configured"
    assert client.get("/health").json()["brain_checked"] is False


def test_health_reports_not_connected_without_a_provider():
    client = TestClient(create_app(Settings()))

    assert client.get("/health").json()["brain"] == "not_connected"


def test_app_exposes_the_provider_on_state():
    provider = FakeProvider()
    app = create_app(Settings(), provider=provider)

    assert app.state.brain is provider


# --- provider timeout ------------------------------------------------------


def test_null_provider_defaults_to_the_configured_timeout():
    assert NullProvider().timeout_seconds == 30


def test_build_provider_passes_the_configured_timeout():
    provider = build_provider(Settings(ai_timeout_seconds=7))

    assert provider.timeout_seconds == 7


def test_app_provider_gets_the_settings_timeout():
    app = create_app(Settings(ai_timeout_seconds=12))

    assert app.state.brain.timeout_seconds == 12
