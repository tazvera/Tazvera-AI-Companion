import pytest
import ratelimit
from ratelimit import FixedWindowRateLimiter

class Clock:
    def __init__(self, value=50.0): self.value=value
    def __call__(self): return self.value
    def advance(self, seconds): self.value += seconds

@pytest.mark.parametrize("limit", [1, 2, 3, 10, 100])
def test_limit_accepts_exactly_configured_requests(limit):
    limiter=FixedWindowRateLimiter(limit=limit, window_seconds=30, clock=Clock())
    results=[limiter.check("client")[0] for _ in range(limit+3)]
    assert sum(results)==limit
    assert results[:limit] == [True]*limit
    assert results[limit:] == [False]*3

def test_window_resets_at_exact_boundary():
    clock=Clock()
    limiter=FixedWindowRateLimiter(limit=1, window_seconds=10, clock=clock)
    assert limiter.check("a")== (True,0)
    clock.advance(9.999)
    assert limiter.check("a")[0] is False
    clock.advance(.001)
    assert limiter.check("a")== (True,0)

def test_clients_do_not_share_counters():
    limiter=FixedWindowRateLimiter(limit=1, window_seconds=10, clock=Clock())
    assert limiter.check("a")== (True,0)
    assert limiter.check("b")== (True,0)
    assert limiter.check("a")[0] is False

def test_reset_clears_all_client_windows():
    limiter=FixedWindowRateLimiter(limit=1, window_seconds=10, clock=Clock())
    limiter.check("a"); limiter.check("b")
    limiter.reset()
    assert limiter._counters == {}
    assert limiter.check("a") == (True,0)

def test_rejected_request_does_not_increment_counter():
    limiter=FixedWindowRateLimiter(limit=1, window_seconds=10, clock=Clock())
    limiter.check("a"); limiter.check("a")
    assert limiter._counters["a"][1] == 1

@pytest.mark.parametrize("limit", [0,-1,True,1.5,"2",None])
def test_invalid_limit_is_rejected(limit):
    with pytest.raises((TypeError,ValueError)):
        FixedWindowRateLimiter(limit=limit, window_seconds=10)

@pytest.mark.parametrize("window", [0,-1,True,1.5,"10",None])
def test_invalid_window_is_rejected(window):
    with pytest.raises((TypeError,ValueError)):
        FixedWindowRateLimiter(limit=1, window_seconds=window)

@pytest.mark.parametrize("key", [None, 1, True, [], {}, ""])
def test_invalid_client_keys_are_rejected(key):
    limiter=FixedWindowRateLimiter(limit=1, window_seconds=10, clock=Clock())
    with pytest.raises((TypeError,ValueError)):
        limiter.check(key)

def test_whitespace_only_key_is_rejected():
    limiter=FixedWindowRateLimiter(limit=1, window_seconds=10, clock=Clock())
    with pytest.raises(ValueError):
        limiter.check("  \t ")

def test_retry_after_decreases_with_time():
    clock=Clock()
    limiter=FixedWindowRateLimiter(limit=1, window_seconds=10, clock=clock)
    limiter.check("a")
    clock.advance(4)
    assert limiter.check("a") == (False,6)

def test_capacity_does_not_evict_live_clients(monkeypatch):
    monkeypatch.setattr(ratelimit,"MAX_TRACKED_KEYS",2)
    limiter=FixedWindowRateLimiter(limit=2,window_seconds=10,clock=Clock())
    limiter.check("a"); limiter.check("b")
    assert limiter.check("c") == (False,10)
    assert set(limiter._counters)=={"a","b"}

def test_capacity_reclaims_expired_clients(monkeypatch):
    monkeypatch.setattr(ratelimit,"MAX_TRACKED_KEYS",1)
    clock=Clock()
    limiter=FixedWindowRateLimiter(limit=1,window_seconds=10,clock=clock)
    limiter.check("old"); clock.advance(10)
    assert limiter.check("new")== (True,0)
    assert set(limiter._counters)=={"new"}
