"""Regression tests for concurrent access and bounded client state."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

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


def concurrent_checks(limiter, key, workers):
    barrier = Barrier(workers)

    def check(_):
        barrier.wait(timeout=5)
        return limiter.check(key)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(check, range(workers)))


@pytest.mark.parametrize(("limit", "workers"), [(1, 8), (2, 16), (5, 40), (13, 64)])
def test_concurrent_requests_never_exceed_limit(limit, workers):
    limiter = FixedWindowRateLimiter(limit=limit, window_seconds=30)
    results = concurrent_checks(limiter, "one-client", workers)
    assert sum(allowed for allowed, _ in results) == limit
    assert all(retry == 0 for allowed, retry in results if allowed)
    assert all(retry >= 1 for allowed, retry in results if not allowed)


def test_concurrent_clients_receive_independent_limits():
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=60)

    def consume(client):
        return [limiter.check(client)[0] for _ in range(3)]

    with ThreadPoolExecutor(max_workers=24) as pool:
        results = list(pool.map(consume, [f"client-{i}" for i in range(24)]))
    assert all(result == [True, True, False] for result in results)


def test_capacity_refuses_new_keys_without_evicting_live_keys(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 2)
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=3, window_seconds=10, clock=clock)
    assert limiter.check("a") == (True, 0)
    assert limiter.check("b") == (True, 0)
    assert limiter.check("c") == (False, 10)
    assert limiter.check("a") == (True, 0)
    assert set(limiter._counters) == {"a", "b"}


def test_capacity_cleanup_reclaims_expired_keys(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 2)
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=10, clock=clock)
    limiter.check("old-a")
    limiter.check("old-b")
    clock.advance(10)
    assert limiter.check("new") == (True, 0)
    assert set(limiter._counters) == {"new"}


def test_capacity_retry_after_uses_earliest_expiry(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 2)
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=20, clock=clock)
    limiter.check("a")
    clock.advance(5)
    limiter.check("b")
    clock.advance(3)
    assert limiter.check("c") == (False, 12)


def test_existing_key_remains_usable_at_capacity(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 1)
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=60, clock=Clock())
    assert limiter.check("known") == (True, 0)
    assert limiter.check("known") == (True, 0)
    assert limiter.check("new")[0] is False


def test_reset_releases_all_capacity():
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=Clock())
    limiter.check("client")
    limiter.reset()
    assert limiter._counters == {}
    assert limiter.check("client") == (True, 0)


@pytest.mark.parametrize("key", [None, 1, True, [], {}])
def test_non_string_keys_are_rejected(key):
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60)
    with pytest.raises(TypeError, match="key"):
        limiter.check(key)


@pytest.mark.parametrize("key", ["", " ", "\t", "\n", " \t "])
def test_blank_keys_are_rejected(key):
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60)
    with pytest.raises(ValueError, match="empty or whitespace"):
        limiter.check(key)


@pytest.mark.parametrize("limit", [True, False, 1.5, "2", None])
def test_non_integer_limits_are_rejected(limit):
    with pytest.raises(TypeError, match="integer"):
        FixedWindowRateLimiter(limit=limit, window_seconds=60)


@pytest.mark.parametrize("window", [True, False, 1.5, "60", None])
def test_non_integer_windows_are_rejected(window):
    with pytest.raises(TypeError, match="integer"):
        FixedWindowRateLimiter(limit=2, window_seconds=window)


@pytest.mark.parametrize("value", [True, "100", None, float("nan"), float("inf")])
def test_invalid_clock_values_are_rejected(value):
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=lambda: value)
    with pytest.raises(ValueError, match="clock"):
        limiter.check("client")


def test_retry_after_rounds_fractional_seconds_up():
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=10, clock=clock)
    limiter.check("client")
    clock.advance(8.6)
    assert limiter.check("client") == (False, 2)


def test_expiry_boundary_is_inclusive():
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=10, clock=clock)
    assert limiter.check("client") == (True, 0)
    clock.advance(9.999)
    assert limiter.check("client")[0] is False
    clock.advance(0.001)
    assert limiter.check("client") == (True, 0)


def test_rejected_requests_do_not_mutate_the_counter():
    clock = Clock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=10, clock=clock)
    limiter.check("client")
    assert limiter.check("client") == (False, 10)
    assert limiter._counters["client"] == (100.0, 1)
    clock.advance(4)
    assert limiter.check("client") == (False, 6)
    assert limiter._counters["client"] == (100.0, 1)


def test_capacity_stays_bounded_under_many_unique_clients(monkeypatch):
    monkeypatch.setattr(ratelimit, "MAX_TRACKED_KEYS", 4)
    limiter = FixedWindowRateLimiter(limit=100, window_seconds=60, clock=Clock())
    results = [limiter.check(f"client-{index}") for index in range(100)]
    assert sum(allowed for allowed, _ in results) == 4
    assert len(limiter._counters) == 4


def test_parallel_activity_and_reset_leave_valid_state():
    limiter = FixedWindowRateLimiter(limit=100, window_seconds=60)

    def work(index):
        if index % 11 == 0:
            limiter.reset()
            return True
        return limiter.check(f"key-{index}")

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(work, range(100)))
    assert len(results) == 100
    assert all(isinstance(key, str) for key in limiter._counters)
    assert all(count > 0 for _start, count in limiter._counters.values())
