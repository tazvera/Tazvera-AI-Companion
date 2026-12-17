from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(**settings) -> TestClient:
    return TestClient(create_app(Settings(**settings)))


def test_the_snapshot_names_every_layer():
    body = client().get("/capabilities").json()

    for layer in ("brain", "memory", "voice", "vision", "chain", "limits"):
        assert layer in body


def test_nothing_is_claimed_when_nothing_is_configured():
    body = client().get("/capabilities").json()

    assert body["brain"]["connected"] is False
    assert body["memory"]["enabled"] is False
    assert body["memory"]["ready"] is False
    assert body["voice"]["enabled"] is False
    assert body["vision"]["enabled"] is False


def test_memory_is_ready_only_with_a_key_and_startup_refuses_without_one():
    from cryptography.fernet import Fernet

    from memory import MemoryKeyError

    with_key = client(
        memory_enabled=True, memory_encryption_key=Fernet.generate_key().decode()
    ).get("/capabilities").json()
    assert with_key["memory"]["ready"] is True

    # Enabling memory without a key is a misconfiguration, and the app says so
    # at startup rather than pretending memory works.
    import pytest

    with pytest.raises(MemoryKeyError):
        client(memory_enabled=True)


def test_the_limits_are_reported_as_configured():
    body = client(rate_limit_requests=7, rate_limit_window_seconds=30).get(
        "/capabilities"
    ).json()

    assert body["limits"]["rate_limit_requests"] == 7
    assert body["limits"]["rate_limit_window_seconds"] == 30


def test_a_local_provider_is_reported_as_connected():
    body = client(ai_provider="local", ai_model="qwen2.5:0.5b").get(
        "/capabilities"
    ).json()

    assert body["brain"]["connected"] is True
    assert body["brain"]["model"] == "qwen2.5:0.5b"
