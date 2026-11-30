"""A limit of requests per client address, kept in memory only (D-0061).

The address is never stored, logged or kept in clear: each one is replaced by an HMAC-SHA-256 under
a secret drawn when the process starts, so that the keys of this process cannot be matched with an
address outside it, and they vanish with it. Each key keeps the instants of its recent requests,
for one window; keys without a recent request are dropped, and the table never holds more than
:data:`MAX_KEYS` keys.
"""

import hashlib
import hmac
import secrets
import time
from collections import deque
lazy from collections.abc import Callable

MAX_KEYS = 100_000
"""Most client keys kept at once: memory stays bounded whatever the traffic."""


class RateLimiter:
    """At most ``limit`` requests per client address in any ``window_s`` seconds."""

    def __init__(
        self,
        *,
        limit: int,
        window_s: float,
        clock: Callable[[], float] = time.monotonic,
        secret: bytes | None = None,
    ) -> None:
        """Count requests in memory, timed by a monotonic ``clock``."""
        if limit < 1 or window_s <= 0:
            message = "a rate limit needs at least one request in a positive window"
            raise ValueError(message)
        self._limit = limit
        self._window_s = window_s
        self._clock = clock
        self._secret = secret if secret is not None else secrets.token_bytes(32)
        self._requests: dict[bytes, deque[float]] = {}

    def wait(self, address: str) -> float:
        """Count a request from ``address``: 0 if it is allowed, else the seconds to wait."""
        now = self._clock()
        key = hmac.digest(self._secret, address.encode(), hashlib.sha256)
        recent = self._recent(key, now)
        if len(recent) >= self._limit:
            return recent[0] + self._window_s - now
        if len(self._requests) >= MAX_KEYS and key not in self._requests:
            self._forget_idle(now)
        self._requests.setdefault(key, recent).append(now)
        return 0.0

    def _recent(self, key: bytes, now: float) -> deque[float]:
        recent = self._requests.get(key, deque())
        while recent and recent[0] <= now - self._window_s:
            recent.popleft()
        return recent

    def _forget_idle(self, now: float) -> None:
        """Drop the keys without a request in the window; if none is idle, the oldest one."""
        idle = [key for key, recent in self._requests.items() if not self._recent(key, now)]
        for key in idle:
            del self._requests[key]
        if len(self._requests) >= MAX_KEYS:
            oldest = min(self._requests, key=lambda key: self._requests[key][-1])
            del self._requests[oldest]
