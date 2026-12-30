"""In-memory fixed-window rate limiter.

Privacy-first by design: the limiter keeps one integer counter per client
key in process memory. It does not log the key, does not persist anything,
and forgets a key as soon as its window expires. That also means limits are
per process — a multi-worker or multi-instance deployment needs a shared
store (Redis or similar) instead.
"""

import math
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

# Safety valve: refuse new keys when every slot is occupied by a live window.
# Expired windows are pruned before the capacity check.
MAX_TRACKED_KEYS = 10_000
MAX_KEY_LENGTH = 256


@dataclass
class FixedWindowRateLimiter:
    """Allow at most limit requests per window_seconds per key."""

    limit: int
    window_seconds: int
    clock: Callable[[], float] = time.monotonic
    _counters: dict[str, tuple[float, int]] = field(
        default_factory=dict, repr=False
    )
    _lock: threading.Lock = field(
        default_factory=threading.Lock, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if isinstance(self.limit, bool) or not isinstance(self.limit, int):
            raise TypeError("rate limit must be an integer")
        if self.limit <= 0:
            raise ValueError("rate limit must be greater than zero")
        if isinstance(self.window_seconds, bool) or not isinstance(self.window_seconds, int):
            raise TypeError("rate limit window must be an integer")
        if self.window_seconds <= 0:
            raise ValueError("rate limit window must be greater than zero")
        if not callable(self.clock):
            raise TypeError("clock must be callable")

    def check(self, key: str) -> tuple[bool, int]:
        """Count one request for key.

        Returns (allowed, retry_after_seconds). retry_after_seconds is 0
        when allowed. When capacity is exhausted, new keys are refused until
        an existing window expires; this bounds memory even if a client sends
        a fresh key on every request.
        """
        if not isinstance(key, str):
            raise TypeError("rate limit key must be a string")
        if not key.strip():
            raise ValueError("rate limit key must not be empty or whitespace")
        if len(key) > MAX_KEY_LENGTH:
            raise ValueError(f"rate limit key must not exceed {MAX_KEY_LENGTH} characters")

        raw_now = self.clock()
        if isinstance(raw_now, bool) or not isinstance(raw_now, (int, float)):
            raise ValueError("rate limiter clock must return a finite number")
        now = float(raw_now)
        if not math.isfinite(now):
            raise ValueError("rate limiter clock must return a finite number")

        with self._lock:
            current = self._counters.get(key)
            if current is None:
                if len(self._counters) >= MAX_TRACKED_KEYS:
                    self._prune(now)
                if len(self._counters) >= MAX_TRACKED_KEYS:
                    earliest_expiry = min(
                        start + self.window_seconds
                        for start, _count in self._counters.values()
                    )
                    return False, max(1, math.ceil(earliest_expiry - now))
                window_start, count = now, 0
            else:
                window_start, count = current
                if now - window_start >= self.window_seconds:
                    window_start, count = now, 0

            if count >= self.limit:
                elapsed = now - window_start
                retry_after = max(1, math.ceil(self.window_seconds - elapsed))
                return False, retry_after

            self._counters[key] = (window_start, count + 1)
            return True, 0

    def reset(self) -> None:
        """Forget every counter (used by tests and on shutdown)."""
        with self._lock:
            self._counters.clear()

    def _prune(self, now: float) -> None:
        """Drop expired windows. Caller must hold the lock."""
        expired = [
            key
            for key, (window_start, _count) in self._counters.items()
            if now - window_start >= self.window_seconds
        ]
        for key in expired:
            del self._counters[key]
