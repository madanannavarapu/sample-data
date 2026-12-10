"""TTL cache with explicit data_stale flags.

Every data source has its own TTL (quotes 15m, NAV 1d, news 30m,
calendar 1d). Nothing is ever served silently stale: a caller always
sees a freshness flag. Empty sources are tracked too.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

TTL_SECONDS: dict[str, float] = {
    "quotes": 15 * 60,
    "nav": 24 * 60 * 60,
    "news": 30 * 60,
    "calendar": 24 * 60 * 60,
}


@dataclass
class CacheEntry:

    value: Any
    source: str = "unknown"       # cache-source key (quotes|nav|news|calendar)
    data_source: str = ""         # actual fetcher name (yfinance|amfi|...)
    fetched_at: float = field(default_factory=time.time)
    stale: bool = False
    empty: bool = False


class TTLCache:
    """In-memory TTL cache keyed by ``source:symbol``.

    ``source`` must be one of the TTL keys (quotes, nav, news, calendar).
    ``data_stale`` lives on every entry so callers never mistake a cache
    hit for a fresh hit. ``data_source`` records which fetcher supplied it.
    """

    def __init__(self, ttls: dict[str, float] | None = None) -> None:
        self._ttls: dict[str, float] = ttls or TTL_SECONDS
        self._store: dict[str, CacheEntry] = {}

    # -- core ----------------------------------------------------------------

    def put(self, source: str, symbol: str, value: Any, data_source: str | None = None) -> None:
        """Store *value* for ``source`` + ``symbol``, marked fresh."""
        self._store[f"{source}:{symbol}"] = CacheEntry(
            value=value, source=source,
            data_source=data_source or source, stale=False, empty=False
        )

    def put_empty(self, source: str, symbol: str, data_source: str | None = None) -> None:
        """Record that *source* + *symbol* returned nothing."""
        self._store[f"{source}:{symbol}"] = CacheEntry(
            value=None, source=source,
            data_source=data_source or source, stale=False, empty=True
        )

    def get(self, source: str, symbol: str) -> CacheEntry | None:
        """Return the entry, updating its ``stale`` flag from the clock.

        Returns ``None`` when nothing is cached at all.
        """
        key = f"{source}:{symbol}"
        entry = self._store.get(key)
        if entry is None:
            return None
        age = time.time() - entry.fetched_at
        entry.stale = age > self._ttls.get(source, max(self._ttls.values()))
        return entry

    def invalidate(self, source: str, symbol: str) -> None:
        """Drop a single entry so the next fetch hits the real source."""
        self._store.pop(f"{source}:{symbol}", None)

    def ages(self) -> dict[str, float]:
        """Seconds since fetch per ``source:symbol`` key."""
        now = time.time()
        return {k: round(now - e.fetched_at, 1)
                for k, e in self._store.items()}

    def clear(self) -> None:
        self._store.clear()

    # -- queries -------------------------------------------------------------

    def health_report(self) -> dict[str, dict[str, int | float]]:
        """Per-source freshness counts. ``stale`` = served-with-flag."""
        report: dict[str, dict[str, int | float]] = {}
        for source in self._ttls:
            entries = [e for e in self._store.values() if e.source == source]
            if not entries:
                report[source] = {"total": 0, "fresh": 0, "stale": 0, "empty": 0}
                continue
            fresh = sum(1 for e in entries if not e.stale and not e.empty)
            stale = sum(1 for e in entries if e.stale and not e.empty)
            empty = sum(1 for e in entries if e.empty)
            oldest = min((time.time() - e.fetched_at) for e in entries)
            report[source] = {"total": len(entries), "fresh": fresh, "stale": stale, "empty": empty, "oldest_age_s": round(oldest, 1)}
        return report

    def source_ttl(self, source: str) -> float | None:
        return self._ttls.get(source)

    def __len__(self) -> int:
        return len(self._store)
