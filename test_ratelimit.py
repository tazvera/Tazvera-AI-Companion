from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from ratelimit import FixedWindowRateLimiter


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


# --- limiter unit tests ----------------------------------------------------


def test_allows_requests_up_to_the_limit():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=3, window_seconds=60, clock=clock)

    assert [limiter.check("a")[0] for _ in range(3)] == [True, True, True]


def test_blocks_the_request_after_the_limit():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=60, clock=clock)

    limiter.check("a")
    limiter.check("a")
    allowed, retry_after = limiter.check("a")

    assert allowed is False
    assert retry_after == 60


def test_retry_after_shrinks_inside_the_window():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=clock)
    limiter.check("a")
    clock.advance(20)

    allowed, retry_after = limiter.check("a")

    assert allowed is False
    assert retry_after == 40


def test_window_expiry_allows_requests_again():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=clock)
    limiter.check("a")
    clock.advance(60)

    assert limiter.check("a")[0] is True


def test_keys_are_counted_separately():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=clock)

    assert limiter.check("a")[0] is True
    assert limiter.check("b")[0] is True
    assert limiter.check("a")[0] is False


def test_reset_clears_all_counters():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=clock)
    limiter.check("a")

    limiter.reset()

    assert limiter.check("a")[0] is True


def test_limit_must_be_positive():
    for bad in (0, -1):
        try:
            FixedWindowRateLimiter(limit=bad, window_seconds=60)
        except ValueError:
            continue
        raise AssertionError("a non-positive limit must be rejected")


def test_window_must_be_positive():
    try:
        FixedWindowRateLimiter(limit=10, window_seconds=0)
    except ValueError:
        pass
    else:
        raise AssertionError("a non-positive window must be rejected")


# --- endpoint behaviour ----------------------------------------------------


def test_chat_returns_429_after_the_limit():
    client = TestClient(create_app(Settings(rate_limit_requests=2)))

    assert client.post("/chat", json={"message": "hi"}).status_code == 200
    assert client.post("/chat", json={"message": "hi"}).status_code == 200

    blocked = client.post("/chat", json={"message": "hi"})

    assert blocked.status_code == 429
    assert blocked.json()["detail"] == "Too many requests"


def test_429_carries_a_retry_after_header():
    client = TestClient(create_app(Settings(rate_limit_requests=1)))
    client.post("/chat", json={"message": "hi"})

    blocked = client.post("/chat", json={"message": "hi"})

    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1


def test_health_is_not_rate_limited():
    client = TestClient(create_app(Settings(rate_limit_requests=1)))
    client.post("/chat", json={"message": "hi"})

    for _ in range(5):
        assert client.get("/health").status_code == 200


def test_root_is_not_rate_limited():
    client = TestClient(create_app(Settings(rate_limit_requests=1)))
    client.post("/chat", json={"message": "hi"})

    assert client.get("/").status_code == 200


def test_each_app_has_its_own_limiter():
    first = TestClient(create_app(Settings(rate_limit_requests=1)))
    second = TestClient(create_app(Settings(rate_limit_requests=1)))

    assert first.post("/chat", json={"message": "hi"}).status_code == 200
    assert first.post("/chat", json={"message": "hi"}).status_code == 429
    assert second.post("/chat", json={"message": "hi"}).status_code == 200


# --- request size cap ------------------------------------------------------


def test_oversized_body_is_rejected_with_413():
    client = TestClient(create_app(Settings(max_request_bytes=100)))

    response = client.post("/chat", json={"message": "a" * 200})

    assert response.status_code == 413
    assert response.json()["detail"] == "Request body too large"


def test_body_within_the_cap_is_accepted():
    client = TestClient(create_app(Settings(max_request_bytes=10_000)))

    response = client.post("/chat", json={"message": "hello"})

    assert response.status_code == 200


def test_size_cap_applies_before_validation():
    client = TestClient(create_app(Settings(max_request_bytes=100)))

    response = client.post("/chat", json={"message": "a" * 5000, "language": "xx"})

    assert response.status_code == 413


def test_invalid_content_length_header_is_rejected():
    client = TestClient(create_app(Settings(max_request_bytes=10_000)))

    response = client.post(
        "/chat",
        content=b'{"message": "hi"}',
        headers={"Content-Type": "application/json", "Content-Length": "abc"},
    )

    assert response.status_code == 400


def test_clock_must_return_a_finite_numeric_value_not_bool_or_text():
    import pytest

    for value in (True, "100", None, float("nan"), float("inf")):
        limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=lambda value=value: value)
        with pytest.raises(ValueError, match="clock"):
            limiter.check("client")


def test_rate_limit_keys_are_bounded_and_not_whitespace():
    import pytest
    from ratelimit import MAX_KEY_LENGTH

    limiter = FixedWindowRateLimiter(limit=2, window_seconds=60)
    for key in ("   ", "x" * (MAX_KEY_LENGTH + 1)):
        with pytest.raises(ValueError, match="rate limit key"):
            limiter.check(key)
    assert limiter.check("client") == (True, 0)
