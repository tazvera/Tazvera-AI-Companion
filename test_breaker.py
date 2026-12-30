"""The runtime is not hammered when it is down, and its reply is scrubbed."""

import json

import pytest

import local_provider
from local_provider import CircuitBreaker, LocalModelProvider, LocalProviderUnavailableError


# --- the breaker itself ----------------------------------------------------


def test_a_fresh_breaker_is_closed():
    assert CircuitBreaker().is_open() is False


def test_it_opens_after_three_failures():
    breaker = CircuitBreaker(threshold=3)
    for _ in range(3):
        breaker.record_failure()

    assert breaker.is_open() is True


def test_one_success_closes_it_again():
    breaker = CircuitBreaker(threshold=2)
    breaker.record_failure()
    breaker.record_failure()
    breaker.record_success()

    assert breaker.is_open() is False


def test_it_closes_when_the_cooldown_ends():
    now = [0.0]
    breaker = CircuitBreaker(threshold=1, cooldown_seconds=10.0, clock=lambda: now[0])
    breaker.record_failure()
    assert breaker.is_open() is True

    now[0] = 11.0
    assert breaker.is_open() is False


# --- through the provider --------------------------------------------------


def fake_urlopen_failing(request, timeout=None):
    raise OSError("connection refused")


def test_repeated_failures_stop_the_calls(monkeypatch):
    provider = LocalModelProvider(model="qwen2.5:0.5b", breaker=CircuitBreaker(threshold=2))
    monkeypatch.setattr(local_provider.urllib.request, "urlopen", fake_urlopen_failing)

    for _ in range(2):
        with pytest.raises(LocalProviderUnavailableError):
            provider.generate("नमस्कार, तू कसा आहेस?", "mr")

    # The third call never reaches the network: it fails at the breaker.
    calls = []
    monkeypatch.setattr(
        local_provider.urllib.request,
        "urlopen",
        lambda *a, **k: calls.append(1) or fake_urlopen_failing(*a, **k),
    )
    with pytest.raises(LocalProviderUnavailableError) as error:
        provider.generate("नमस्कार, तू कसा आहेस?", "mr")

    assert "rested" in str(error.value)
    assert calls == []


def test_a_reply_that_quotes_a_secret_is_scrubbed(monkeypatch):
    class FakeResponse:
        status = 200

        def read(self):
            return json.dumps(
                {"response": "तुझी key sk-abcdefghijklmnop1234 आहे, ती सांभाळ."}
            ).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        local_provider.urllib.request, "urlopen", lambda *a, **k: FakeResponse()
    )
    reply = LocalModelProvider(model="qwen2.5:0.5b").generate("माझी key काय आहे?", "mr")

    assert "sk-abcdefghijklmnop1234" not in reply
    assert "***REDACTED***" in reply


def test_breaker_rejects_invalid_threshold_and_cooldown():
    for threshold in (0, -1, True, 1.5):
        with pytest.raises(ValueError, match="threshold"):
            CircuitBreaker(threshold=threshold)
    for cooldown in (0, -1, float("nan"), float("inf"), True):
        with pytest.raises(ValueError, match="cooldown"):
            CircuitBreaker(cooldown_seconds=cooldown)
    with pytest.raises(TypeError, match="clock"):
        CircuitBreaker(clock=123)
