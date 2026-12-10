"""Smart-money fetcher — bulk/block deal presence (NSE archives).

Bulk and block deals are disclosed daily; a recent institutional-sized
print is a genuine smart-money cue. Exchange archive paths change, so
this tries candidate patterns and degrades to an empty flag — the
factor layer treats missing as neutral, never as bearish.
"""

from __future__ import annotations

import datetime as _dt

import requests

from finance_mcp.cache import TTLCache

_PATTERNS = [
    "https://archives.nseindia.com/products/content/eq_blkdeals_{d}.csv",
    "https://archives.nseindia.com/products/content/eq_blockdeals_{d}.csv",
]
_HEADERS = {"User-Agent": "finance-mcp/0.1.0"}


def _dates() -> list[str]:
    out = []
    day = _dt.date.today()
    for _ in range(7):
        out.append(day.strftime("%d%m%Y"))
        day -= _dt.timedelta(days=1)
    return out


def _mentions(text: str, symbol: str) -> bool:
    base = symbol.split(".")[0].upper()
    for line in text.splitlines()[1:]:
        if not line.strip():
            continue
        if line.split(",")[0].strip().strip('"').upper() == base:
            return True
    return False


def check_many(symbols: list[str],
               cache: TTLCache | None = None) -> dict[str, str]:
    """One archive download per day/pattern, all *symbols* checked at once.

    Returns {symbol: evidence_date} for symbols with a recent print.
    """
    pending = {s.split(".")[0].upper(): s for s in symbols}
    found: dict[str, str] = {}
    day = _dt.date.today()
    for _ in range(7):
        if not pending:
            break
        d = day.strftime("%d%m%Y")
        day -= _dt.timedelta(days=1)
        for pat in _PATTERNS:
            if not pending:
                break
            try:
                r = requests.get(pat.format(d=d), headers=_HEADERS,
                                 timeout=20)
                if r.status_code != 200 or not r.text.strip():
                    continue
                for line in r.text.splitlines()[1:]:
                    if not line.strip():
                        continue
                    base = line.split(",")[0].strip().strip('"').upper()
                    if base in pending:
                        orig = pending.pop(base)
                        found[orig] = d
                        if cache is not None:
                            cache.put("smartmoney", orig, "1",
                                      data_source=d)
            except Exception:
                continue
    return found


def fetch_smart_money(symbol: str,
                      cache: TTLCache | None = None) -> tuple[bool, str]:
    """Return ``(deal_seen, evidence_date_or_empty)`` for a symbol."""
    if cache is not None:
        entry = cache.get("smartmoney", symbol)
        if entry is not None and not entry.stale and not entry.empty:
            return str(entry.value) == "1", str(entry.data_source)
    for d in _dates():
        for pat in _PATTERNS:
            try:
                r = requests.get(pat.format(d=d), headers=_HEADERS,
                                 timeout=20)
                if r.status_code != 200 or not r.text.strip():
                    continue
                if _mentions(r.text, symbol):
                    if cache is not None:
                        cache.put("smartmoney", symbol, "1",
                                  data_source=d)
                    return True, d
            except Exception:
                continue
    if cache is not None:
        cache.put_empty("smartmoney", symbol)
    return False, ""
