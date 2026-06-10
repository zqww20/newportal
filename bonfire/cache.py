"""On-disk cache (SQLite) for DNS, HTTP, and discovery-source results.

Re-runs are cheap because resolved/NXDOMAIN verdicts and confirmed portal
pages are persisted with a TTL.  The cache is written incrementally, so a run
that is interrupted does not lose the work it already did.

Thread-safety: a single connection is shared with ``check_same_thread=False``
and every access is guarded by one lock.  That serialises cache I/O, which is
fine — the expensive work (network) happens outside the lock.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from typing import Any, Dict, Optional

from . import config


class Cache:
    def __init__(self, path: str = config.DEFAULT_CACHE_PATH, enabled: bool = True):
        self.enabled = enabled
        self._lock = threading.Lock()
        self._conn: Optional[sqlite3.Connection] = None
        if not enabled:
            return
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS dns (
                host TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                ips TEXT,
                checked_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS http (
                url TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                checked_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS source (
                key TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                checked_at REAL NOT NULL
            );
            """
        )
        self._conn.commit()

    # -- DNS -------------------------------------------------------------
    def get_dns(self, host: str, ttl: float = config.DNS_CACHE_TTL) -> Optional[Dict[str, Any]]:
        if not self.enabled:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT status, ips, checked_at FROM dns WHERE host=?", (host,)
            ).fetchone()
        if not row:
            return None
        status, ips, checked_at = row
        if time.time() - checked_at > ttl:
            return None
        return {"status": status, "ips": json.loads(ips) if ips else [], "checked_at": checked_at}

    def set_dns(self, host: str, status: str, ips: list[str]) -> None:
        if not self.enabled:
            return
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO dns(host, status, ips, checked_at) VALUES (?,?,?,?)",
                (host, status, json.dumps(ips), time.time()),
            )
            self._conn.commit()

    # -- HTTP ------------------------------------------------------------
    def get_http(self, url: str, ttl: float = config.HTTP_CACHE_TTL) -> Optional[Dict[str, Any]]:
        if not self.enabled:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT payload, checked_at FROM http WHERE url=?", (url,)
            ).fetchone()
        if not row:
            return None
        payload, checked_at = row
        if time.time() - checked_at > ttl:
            return None
        data = json.loads(payload)
        data["checked_at"] = checked_at
        return data

    def set_http(self, url: str, payload: Dict[str, Any]) -> None:
        if not self.enabled:
            return
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO http(url, payload, checked_at) VALUES (?,?,?)",
                (url, json.dumps(payload), time.time()),
            )
            self._conn.commit()

    # -- Discovery sources ----------------------------------------------
    def get_source(self, key: str, ttl: float = config.SOURCE_CACHE_TTL) -> Optional[Any]:
        if not self.enabled:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT payload, checked_at FROM source WHERE key=?", (key,)
            ).fetchone()
        if not row:
            return None
        payload, checked_at = row
        if time.time() - checked_at > ttl:
            return None
        return json.loads(payload)

    def set_source(self, key: str, payload: Any) -> None:
        if not self.enabled:
            return
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO source(key, payload, checked_at) VALUES (?,?,?)",
                (key, json.dumps(payload), time.time()),
            )
            self._conn.commit()

    def close(self) -> None:
        if self._conn is not None:
            with self._lock:
                self._conn.close()
                self._conn = None
