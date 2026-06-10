"""Concurrency helpers: a global work pool and per-host rate limiting."""

from __future__ import annotations

import threading
import time
from typing import Dict


class RateLimiter:
    """Enforce a minimum interval between calls keyed by an arbitrary string.

    Used to be polite to discovery-source APIs (one key per source host) and,
    optionally, to space out probes to the same portal host.  Thread-safe.
    """

    def __init__(self, min_interval: float) -> None:
        self.min_interval = max(0.0, float(min_interval))
        self._next_allowed: Dict[str, float] = {}
        self._lock = threading.Lock()

    def wait(self, key: str) -> None:
        if self.min_interval <= 0:
            return
        while True:
            with self._lock:
                now = time.monotonic()
                earliest = self._next_allowed.get(key, 0.0)
                if now >= earliest:
                    # Reserve the next slot before releasing the lock.
                    self._next_allowed[key] = now + self.min_interval
                    return
                sleep_for = earliest - now
            time.sleep(sleep_for)


def host_of(url_or_host: str) -> str:
    """Best-effort host extraction for rate-limiter keys."""
    s = url_or_host
    if "://" in s:
        s = s.split("://", 1)[1]
    s = s.split("/", 1)[0]
    return s.split("@")[-1].split(":")[0].lower()
