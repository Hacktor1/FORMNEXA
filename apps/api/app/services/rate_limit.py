"""Process-local sliding-window rate limiter.

The application runs a single uvicorn worker in the container, so one process
holds the counters.  For a single-replica deployment this is sufficient;
before running several workers/replicas, move the counters to a shared store
(Redis/Postgres) or enforce the limits at the edge.  The API never treats this
as a substitute for infrastructure-level abuse protection.
"""
from __future__ import annotations

import hashlib
import threading
import time
from collections import defaultdict, deque
from typing import Iterable


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def try_consume(self, keys: Iterable[tuple[str, int, int]]) -> tuple[bool, int]:
        """Atomically check and record several key/window limits.

        ``keys`` is an iterable of ``(key, limit, window_seconds)``.  The
        window is part of the bucket key: the same e-mail address used for
        login (10/15m) and password reset (5/60m) must not consume each
        other's budget.  If any key is over its limit, nothing is recorded.
        Returns ``(allowed, retry_after_seconds)``.
        """
        now = time.monotonic()
        prepared = list(keys)
        with self._lock:
            # Drop empty buckets so the map does not grow without bound.
            for bucket in list(self._hits):
                hits = self._hits[bucket]
                while hits and now - hits[0] >= bucket[2]:
                    hits.popleft()
                if not hits:
                    del self._hits[bucket]

            retry = 0
            for key, limit, window in prepared:
                if limit <= 0:
                    return False, window
                hits = self._hits[(key, limit, window)]
                if len(hits) >= limit:
                    retry = max(retry, int(window - (now - hits[0])) + 1)
            if retry:
                return False, retry

            for key, limit, window in prepared:
                self._hits[(key, limit, window)].append(now)
            return True, 0


rate_limiter = RateLimiter()


def email_key(email: str) -> str:
    digest = hashlib.sha256(email.lower().encode("utf-8")).hexdigest()
    return f"email:{digest[:32]}"


def ip_key(ip: str) -> str:
    return f"ip:{ip}"