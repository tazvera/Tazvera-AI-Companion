import pytest
from local_provider import CircuitBreaker, LocalProviderSecurityError, validate_loopback_url

class Clock:
    def __init__(self, value=10.0): self.value = value
    def __call__(self): return self.value
    def advance(self, seconds): self.value += seconds

def test_breaker_starts_closed():
    breaker = CircuitBreaker(clock=Clock())
    assert breaker.is_open() is False
    assert breaker.failures == 0

def test_breaker_opens_at_threshold():
    breaker = CircuitBreaker(threshold=3, clock=Clock())
    breaker.record_failure()
    breaker.record_failure()
    assert breaker.is_open() is False
    breaker.record_failure()
    assert breaker.is_open() is True

def test_breaker_stays_open_until_cooldown():
    clock = Clock()
    breaker = CircuitBreaker(threshold=1, cooldown_seconds=5, clock=clock)
    breaker.record_failure()
    assert breaker.is_open() is True
    clock.advance(4.99)
    assert breaker.is_open() is True
    clock.advance(.01)
    assert breaker.is_open() is False

def test_success_closes_breaker_and_clears_failures():
    breaker = CircuitBreaker(threshold=2, clock=Clock())
    breaker.record_failure()
    breaker.record_failure()
    assert breaker.is_open()
    breaker.record_success()
    assert breaker.is_open() is False
    assert breaker.failures == 0

def test_failure_after_cooldown_reopens_from_zero():
    clock = Clock()
    breaker = CircuitBreaker(threshold=1, cooldown_seconds=2, clock=clock)
    breaker.record_failure()
    clock.advance(2)
    assert breaker.is_open() is False
    breaker.record_failure()
    assert breaker.is_open() is True

@pytest.mark.parametrize("threshold", [0, -1, True, 1.5, "3", None])
def test_invalid_breaker_threshold_is_rejected(threshold):
    with pytest.raises(ValueError):
        CircuitBreaker(threshold=threshold)

@pytest.mark.parametrize("cooldown", [0, -1, True, float("nan"), float("inf"), "3"])
def test_invalid_cooldown_is_rejected(cooldown):
    with pytest.raises(ValueError):
        CircuitBreaker(cooldown_seconds=cooldown)

def test_non_callable_clock_is_rejected():
    with pytest.raises(TypeError):
        CircuitBreaker(clock=123)

@pytest.mark.parametrize("url", [
    "http://127.0.0.1:11434", "http://localhost:11434",
    "http://[::1]:11434", "127.0.0.1:11434",
])
def test_local_provider_accepts_loopback_urls(url):
    assert validate_loopback_url(url).startswith("http://")

@pytest.mark.parametrize("url", [
    "http://example.com", "http://8.8.8.8", "https://192.168.0.2",
    "ftp://127.0.0.1", "http://user:pass@127.0.0.1",
    "http://127.0.0.1/path", "http://127.0.0.1/?q=x",
    "http://127.0.0.1/#fragment", "http://127.0.0.1:99999",
])
def test_local_provider_rejects_unsafe_urls(url):
    with pytest.raises(LocalProviderSecurityError):
        validate_loopback_url(url)
