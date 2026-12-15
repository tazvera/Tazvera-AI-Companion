"""In-memory fixed-window rate limiter.

Privacy-first by design: the limiter keeps one integer counter per client
key in process memory. It does not log the key, does not persist anything,
and forgets a key as soon as its window expires. That also means limits are
per process — a multi-worker or multi-instance deployment needs a shared
store (Redis or similar) instead.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass, field

# Safety valve: stop the counter dict from growing without bound if a lot of
# distinct keys arrive. Expired windows are dropped when this is reached.
MAX_TRACKED_KEYS = 10_000


@dataclass
class FixedWindowRateLimiter:
    """Allow at most ``limit`` requests per ``window_seconds`` per key."""

    limit: int
    window_seconds: int
    clock: Callable[[], float] = time.monotonic
    _counters: dict[str, tuple[float, int]] = field(
        default_factory=dict, repr=False
    )

    def __post_init__(self) -> None:
        if self.limit <= 0:
            raise ValueError("rate limit must be greater than zero")
        if self.window_seconds <= 0:
            raise ValueError("rate limit window must be greater than zero")

    def check(self, key: str) -> tuple[bool, int]:
        """Count one request for ``key``.

        Returns ``(allowed, retry_after_seconds)``. ``retry_after_seconds``
        is 0 when the request is allowed.
        """
        now = self.clock()
        window_start, count = self._counters.get(key, (now, 0))

        if now - window_start >= self.window_seconds:
            window_start, count = now, 0

        if count >= self.limit:
            elapsed = now - window_start
            retry_after = max(1, int(round(self.window_seconds - elapsed)))
            return False, retry_after

        self._counters[key] = (window_start, count + 1)
        self._prune(now)
        return True, 0

    def reset(self) -> None:
        """Forget every counter (used by tests and on shutdown)."""
        self._counters.clear()

    def _prune(self, now: float) -> None:
        if len(self._counters) <= MAX_TRACKED_KEYS:
            return

        expired = [
            key
            for key, (window_start, _count) in self._counters.items()
            if now - window_start >= self.window_seconds
        ]
        for key in expired:
            del self._counters[key]
