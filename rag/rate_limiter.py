"""Process-local, thread-safe sliding-window limiter for shared Groq credentials."""
from __future__ import annotations

import threading
import time
from collections import deque


class RateLimitExceeded(RuntimeError):
    """The app-wide request budget is temporarily exhausted."""


class SlidingWindowRateLimiter:
    def __init__(self, limit: int, window_seconds: int = 60):
        self.limit = max(1, limit)
        self.window_seconds = max(1, window_seconds)
        self._calls: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        now = time.monotonic()
        with self._lock:
            while self._calls and now - self._calls[0] >= self.window_seconds:
                self._calls.popleft()
            if len(self._calls) >= self.limit:
                raise RateLimitExceeded("The shared Groq request limit is temporarily reached. Wait one minute or use retrieval-only mode.")
            self._calls.append(now)
