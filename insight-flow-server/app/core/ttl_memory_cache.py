"""Thread-safe in-process TTL key/value store (single API worker)."""

from __future__ import annotations

import threading
import time
from typing import Any


class TtlMemoryCache:
    """Process-local cache with monotonic TTL and max-entry eviction."""

    def __init__(self, *, max_entries: int = 2048) -> None:
        self._max_entries = max(1, max_entries)
        self._lock = threading.RLock()
        self._entries: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        now = time.monotonic()
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if expires_at <= now:
                del self._entries[key]
                return None
            return value

    def set(self, key: str, value: Any, *, ttl_seconds: float) -> None:
        if ttl_seconds <= 0:
            return
        expires_at = time.monotonic() + ttl_seconds
        with self._lock:
            self._entries[key] = (expires_at, value)
            self._evict_if_needed_locked()

    def delete(self, key: str) -> None:
        with self._lock:
            self._entries.pop(key, None)

    def delete_prefix(self, prefix: str) -> None:
        with self._lock:
            doomed = [key for key in self._entries if key.startswith(prefix)]
            for key in doomed:
                del self._entries[key]

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def _evict_if_needed_locked(self) -> None:
        overflow = len(self._entries) - self._max_entries
        if overflow <= 0:
            return
        # Drop soonest-expiring keys first.
        ordered = sorted(self._entries.items(), key=lambda item: item[1][0])
        for key, _ in ordered[:overflow]:
            del self._entries[key]
