"""A small TTL cache so a repeated call does not hammer a public endpoint."""

from __future__ import annotations

import threading
import time
from collections.abc import Hashable
from typing import Any

_MISSING = object()


class TTLCache:
    """Bounded, thread-safe, time-to-live cache keyed by anything hashable."""

    def __init__(
        self,
        ttl: float = 60.0,
        max_entries: int = 256,
        *,
        clock: Any = time.monotonic,
    ) -> None:
        self.ttl = ttl
        self.max_entries = max(1, max_entries)
        self._clock = clock
        self._values: dict[Hashable, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: Hashable) -> Any:
        with self._lock:
            entry = self._values.get(key)
            if entry is None:
                return _MISSING
            expires_at, value = entry
            if float(self._clock()) >= expires_at:
                self._values.pop(key, None)
                return _MISSING
            return value

    def set(self, key: Hashable, value: Any) -> None:
        with self._lock:
            if len(self._values) >= self.max_entries:
                self._values.pop(next(iter(self._values)))
            self._values[key] = (float(self._clock()) + self.ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._values.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._values)


MISSING = _MISSING
