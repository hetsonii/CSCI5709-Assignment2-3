"""
Assignment 3 server-side optimization: a small hand-rolled in-memory TTL
cache for the hottest read in the API, GET /groups/{group_id}/expenses.

Kept dependency-free (no Redis/memcached) since a single-process deployment
doesn't need a distributed cache to demonstrate the win, and it keeps the
optimization easy to explain in the report. Entries are invalidated
explicitly on writes (create_expense) rather than relying on the TTL alone,
so a client never sees stale data after adding an expense.
"""

import time
import threading
from typing import Any, Optional


class TTLCache:
    def __init__(self, ttl_seconds: float):
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if time.monotonic() > expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._store[key] = (time.monotonic() + self.ttl_seconds, value)

    def invalidate(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)


expenses_cache = TTLCache(ttl_seconds=30)
