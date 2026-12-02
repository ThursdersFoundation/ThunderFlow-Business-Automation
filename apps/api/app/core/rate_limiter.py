"""In-memory sliding-window rate limiter.

Uses a process-local store with a lock — sufficient for a single API
instance and for tests. For multi-instance deployments swap the store for
Redis (``REDIS_URL`` is already in settings) keeping the same interface.
"""

import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import Request

from app.core.config import settings
from app.core.exceptions import RateLimitError


class SlidingWindowRateLimiter:
    """Fixed cleanup, sliding window counter keyed by arbitrary strings."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._last_cleanup = time.monotonic()

    def check(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        """Returns ``(allowed, remaining)`` and records the hit when allowed."""
        now = time.monotonic()
        self._cleanup(now)
        with self._lock:
            hits = self._hits[key]
            cutoff = now - window_seconds
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= limit:
                return False, 0
            hits.append(now)
            return True, limit - len(hits)

    def _cleanup(self, now: float) -> None:
        """Drop stale buckets periodically to bound memory usage."""
        with self._lock:
            if now - self._last_cleanup < 60:
                return
            self._last_cleanup = now
            stale = [key for key, hits in self._hits.items() if not hits]
            for key in stale:
                self._hits.pop(key, None)


limiter = SlidingWindowRateLimiter()


def rate_limit(limit: int | None = None, window_seconds: int | None = None) -> Callable[[Request], None]:
    """Dependency factory — raise ``429`` when the caller exceeds the budget."""

    def dependency(request: Request) -> None:
        effective_limit = limit or settings.RATE_LIMIT_REQUESTS
        effective_window = window_seconds or settings.RATE_LIMIT_WINDOW_SECONDS
        client_ip = request.client.host if request.client else "unknown"
        key = f"{client_ip}:{request.url.path}"
        allowed, _remaining = limiter.check(key, effective_limit, effective_window)
        if not allowed:
            raise RateLimitError(retry_after=effective_window)

    return dependency
