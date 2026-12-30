"""Thread-safety, capacity and input-validation tests for the limiter."""

from concurrent.futures import ThreadPoolExecutor
import threading

import pytest

import ratelimit
from ratelimit import FixedWindowRateLimiter


class Clock:
    def __init__(self, value=100.0):
        self.value = value

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


def _concurrent_checks(limiter, key, count):
    barrier = threading.Barrier(count)

    def check():
        barrier.wait(timeout=3)
        return limiter.check(key)

    with ThreadPoolExecutor(max_workers=count) as pool:
        return list(pool.map(lambda _index: check(), range(count)))


def test_concurrent_requests_never_exceed_the_limit():
    limiter = FixedWindowRateLimiter(limit=5, window_seconds=60)
    results = _concurrent_checks(limiter, "same-client", 40)

    assert sum(allowed for allowed, _retry in results) == 5
    assert all(retry == 0 for allowed, retry in results if allowed)
    assert all(retry >= 1 for allowed, retry in results if not allowed)


def test_concurrent_requests_count_independent_keys_separately():
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60)
    barrier = threading.Barrier(12)

    def check(index):
        barrier.wait(timeout=3)
        return limiter.check(f"client-{index}")

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(check, range(12)))

    assert all(result == (True, 0) for result in results)


def test_capacity_refuses_new_keys_instead_of_growing_forever(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 3)
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=10, window_seconds=60, clock=clock)

    assert limiter.check("one") == (True, 0)
    assert limiter.check("two") == (True, 0)
    assert limiter.check("three") == (True, 0)
    assert limiter.check("four") == (False, 60)
    assert len(limiter._counters) == 3


def test_capacity_check_prunes_expired_keys_before_refusing(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 2)
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=10, window_seconds=60, clock=clock)
    limiter.check("old-a")
    limiter.check("old-b")
    clock.advance(60)

    assert limiter.check("new") == (True, 0)
    assert set(limiter._counters) == {"new"}


def test_capacity_retry_after_uses_the_earliest_expiring_window(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 2)
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=10, window_seconds=60, clock=clock)
    limiter.check("first")
    clock.advance(15)
    limiter.check("second")
    clock.advance(10)

    allowed, retry_after = limiter.check("third")

    assert allowed is False
    assert retry_after == 35


def test_capacity_does_not_block_an_existing_key(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 1)
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=60, clock=Clock())

    assert limiter.check("known") == (True, 0)
    assert limiter.check("known") == (True, 0)
    assert limiter.check("new")[0] is False


def test_reset_is_safe_and_clears_capacity():
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=Clock())
    limiter.check("client")
    limiter.reset()

    assert limiter._counters == {}
    assert limiter.check("client") == (True, 0)


@pytest.mark.parametrize("key", ["", None, 3, [], {}])
def test_invalid_client_keys_are_rejected(key):
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=Clock())

    if key == "":
        with pytest.raises(ValueError, match="must not be empty"):
            limiter.check(key)
    else:
        with pytest.raises(TypeError, match="must be a string"):
            limiter.check(key)


@pytest.mark.parametrize("clock_value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_clock_values_are_rejected(clock_value):
    limiter = FixedWindowRateLimiter(
        limit=1, window_seconds=60, clock=lambda: clock_value
    )

    with pytest.raises(ValueError, match="finite"):
        limiter.check("client")


def test_fractional_retry_after_rounds_up_not_down():
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=10, clock=clock)
    limiter.check("client")
    clock.advance(8.6)

    assert limiter.check("client") == (False, 2)


@pytest.mark.parametrize("limit", [True, 1.5, "2"])
def test_limit_must_be_an_integer(limit):
    with pytest.raises(TypeError, match="integer"):
        FixedWindowRateLimiter(limit=limit, window_seconds=60)


@pytest.mark.parametrize("window", [True, 1.5, "60"])
def test_window_must_be_an_integer(window):
    with pytest.raises(TypeError, match="integer"):
        FixedWindowRateLimiter(limit=2, window_seconds=window)


def test_clock_must_be_callable():
    with pytest.raises(TypeError, match="callable"):
        FixedWindowRateLimiter(limit=2, window_seconds=60, clock=42)


def test_repeated_checks_do_not_exceed_limit_after_window_reset():
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=10, clock=clock)

    assert limiter.check("client") == (True, 0)
    assert limiter.check("client") == (True, 0)
    assert limiter.check("client")[0] is False
    clock.advance(10)
    assert limiter.check("client") == (True, 0)
    assert limiter.check("client") == (True, 0)
    assert limiter.check("client")[0] is False


def test_full_capacity_with_multiple_expiries_refuses_until_first_expiry(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 2)
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=5, window_seconds=20, clock=clock)
    limiter.check("first")
    clock.advance(5)
    limiter.check("second")
    clock.advance(2)

    assert limiter.check("third") == (False, 13)
    clock.advance(13)
    assert limiter.check("third") == (True, 0)


def test_capacity_remains_bounded_under_many_unique_keys(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 4)
    limiter = FixedWindowRateLimiter(limit=100, window_seconds=60, clock=Clock())

    outcomes = [limiter.check(f"unique-{index}") for index in range(100)]

    assert sum(allowed for allowed, _retry in outcomes) == 4
    assert len(limiter._counters) == 4


def test_concurrent_reset_and_check_leave_a_valid_counter_mapping():
    limiter = FixedWindowRateLimiter(limit=100, window_seconds=60)

    def reset():
        limiter.reset()
        return True

    def check(index):
        return limiter.check(f"key-{index}")

    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(check, index) for index in range(80)]
        futures.extend(pool.submit(reset) for _ in range(10))
        results = [future.result(timeout=5) for future in futures]

    assert all(isinstance(result, (tuple, bool)) for result in results)
    assert all(isinstance(key, str) for key in limiter._counters)
    assert all(count >= 1 for _start, count in limiter._counters.values())


def test_window_expiry_at_exact_boundary_is_allowed():
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=30, clock=clock)
    limiter.check("client")
    clock.advance(30)

    assert limiter.check("client") == (True, 0)


def test_retry_after_is_never_zero_for_a_blocked_request():
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=3, clock=clock)
    limiter.check("client")
    clock.advance(2.999)

    allowed, retry_after = limiter.check("client")

    assert allowed is False
    assert retry_after == 1
