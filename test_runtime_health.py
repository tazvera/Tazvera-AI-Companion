import importlib.util
import io
import json
import urllib.error
from pathlib import Path

import pytest

import local_provider
from local_provider import LocalModelProvider, LocalProviderUnavailableError
from redact import MIN_SECRET_LENGTH, REDACTED, redact_secrets


class FakeResponse:
    def __init__(self, payload, status: int = 200) -> None:
        self._buffer = io.BytesIO(json.dumps(payload).encode("utf-8"))
        self.status = status

    def read(self) -> bytes:
        return self._buffer.read()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def provider(**overrides) -> LocalModelProvider:
    options = {"model": "gemma2:2b", "timeout_seconds": 5}
    options.update(overrides)
    return LocalModelProvider(**options)


# --- runtime health --------------------------------------------------------


def test_health_lists_installed_models(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["method"] = request.get_method()
        return FakeResponse(
            {"models": [{"name": "gemma2:2b"}, {"name": "qwen2.5:3b"}]}
        )

    monkeypatch.setattr(local_provider.urllib.request, "urlopen", fake_urlopen)

    health = provider().check_runtime_health()

    assert health["reachable"] is True
    assert health["model_installed"] is True
    assert health["installed_models"] == ["gemma2:2b", "qwen2.5:3b"]
    assert captured["url"].endswith("/api/tags")
    assert captured["method"] == "GET"


def test_health_reports_a_missing_model(monkeypatch):
    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse({"models": [{"name": "qwen2.5:3b"}]}),
    )

    health = provider(model="gemma2:2b").check_runtime_health()

    assert health["model_installed"] is False


def test_health_matches_a_model_without_its_tag(monkeypatch):
    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse({"models": [{"name": "gemma2:latest"}]}),
    )

    assert provider(model="gemma2:2b").check_runtime_health()["model_installed"] is True


def test_health_never_downloads_anything(monkeypatch):
    calls = []

    def fake_urlopen(request, timeout=None):
        calls.append((request.full_url, request.get_method()))
        return FakeResponse({"models": []})

    monkeypatch.setattr(local_provider.urllib.request, "urlopen", fake_urlopen)

    provider().check_runtime_health()

    assert calls == [("http://127.0.0.1:11434/api/tags", "GET")]


def test_health_unreachable_runtime_raises(monkeypatch):
    def fake_urlopen(request, timeout=None):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(local_provider.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(LocalProviderUnavailableError, match="unreachable"):
        provider().check_runtime_health()


def test_health_rejects_an_unexpected_payload(monkeypatch):
    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse({"models": "nope"}),
    )

    with pytest.raises(LocalProviderUnavailableError, match="Unexpected"):
        provider().check_runtime_health()


def test_health_rejects_invalid_json(monkeypatch):
    class BadResponse(FakeResponse):
        def read(self) -> bytes:
            return b"<html>"

    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda request, timeout=None: BadResponse({}),
    )

    with pytest.raises(LocalProviderUnavailableError, match="invalid JSON"):
        provider().check_runtime_health()


# --- redaction -------------------------------------------------------------


def test_google_style_key_is_scrubbed():
    scrubbed = redact_secrets("failed with AIzaSyABCDEFGHIJKLMNOP here")

    assert "AIzaSyABCDEFGHIJKLMNOP" not in scrubbed
    assert REDACTED in scrubbed


def test_bearer_token_is_scrubbed():
    scrubbed = redact_secrets("Authorization: Bearer abc.def-123")

    assert "abc.def-123" not in scrubbed


def test_github_token_is_scrubbed():
    assert "ghp_" not in redact_secrets("token ghp_abcdefghijklmnopqrstuvwx")


def test_literal_secrets_are_scrubbed():
    assert "my-secret-value" not in redact_secrets("boom my-secret-value", ["my-secret-value"])


def test_short_secrets_are_left_alone():
    assert redact_secrets("ab", ["ab"]) == "ab"
    assert MIN_SECRET_LENGTH == 4


def test_plain_text_is_unchanged():
    assert redact_secrets("nothing to hide") == "nothing to hide"


def test_a_model_error_is_scrubbed_before_it_becomes_an_exception(monkeypatch):
    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse(
            {"error": "bad key AIzaSyABCDEFGHIJKLMNOP"}
        ),
    )

    with pytest.raises(LocalProviderUnavailableError) as caught:
        provider().generate("hello", "en")

    assert "AIzaSyABCDEFGHIJKLMNOP" not in str(caught.value)


# --- verification script ---------------------------------------------------


def load_script():
    path = Path(__file__).parent / "scripts" / "verify_local_runtime.py"
    spec = importlib.util.spec_from_file_location("verify_local_runtime", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_script_reports_a_missing_model(monkeypatch, capsys):
    script = load_script()
    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse({"models": []}),
    )

    exit_code = script.run_verification("http://127.0.0.1:11434", "gemma2:2b", 5, False)

    output = capsys.readouterr().out
    assert exit_code == 1
    assert "ollama pull gemma2:2b" in output


def test_script_passes_when_the_model_is_installed(monkeypatch, capsys):
    script = load_script()
    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse({"models": [{"name": "gemma2:2b"}]}),
    )

    assert script.run_verification("http://127.0.0.1:11434", "gemma2:2b", 5, False) == 0
    assert "OK" in capsys.readouterr().out


def test_script_rejects_a_cloud_url(capsys):
    script = load_script()

    assert script.run_verification("https://api.openai.com", "gemma2:2b", 5, False) == 2
    assert "CONFIG ERROR" in capsys.readouterr().out


# --- /brain/status ---------------------------------------------------------


def test_brain_status_says_none_when_no_provider_is_configured():
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    body = TestClient(create_app(Settings())).get("/brain/status").json()

    assert body["provider"] == "none"
    assert body["connected"] is False


def test_brain_status_reports_the_local_model(monkeypatch):
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse(
            {"models": [{"name": "qwen2.5:0.5b"}]}
        ),
    )
    settings = Settings(ai_provider="local", ai_model="qwen2.5:0.5b")

    body = TestClient(create_app(settings)).get("/brain/status").json()

    assert body["provider"] == "local"
    assert body["connected"] is True
    assert body["model_installed"] is True
    assert body["installed_models"] == ["qwen2.5:0.5b"]


def test_brain_status_is_503_when_the_runtime_is_down(monkeypatch):
    import urllib.error

    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    def fake_urlopen(request, timeout=None):
        raise urllib.error.URLError("refused")

    monkeypatch.setattr(local_provider.urllib.request, "urlopen", fake_urlopen)
    settings = Settings(ai_provider="local", ai_model="qwen2.5:0.5b")

    response = TestClient(create_app(settings)).get("/brain/status")

    assert response.status_code == 503
    assert response.json()["detail"] == "The local model runtime is unreachable."


def test_brain_status_reports_a_missing_model(monkeypatch):
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse({"models": [{"name": "other:1b"}]}),
    )
    settings = Settings(ai_provider="local", ai_model="qwen2.5:0.5b")

    body = TestClient(create_app(settings)).get("/brain/status").json()

    assert body["reachable"] is True
    assert body["model_installed"] is False
