"""Delivery% fetcher — NSE full bhavcopy (free daily CSV).

Tries the latest trading day first, walking back up to 7 days to skip
weekends/holidays. Parses the DELIV-percentage column by header name so
column shifts don't silently break it. Misses set the empty flag —
never a fabricated number.
"""

from __future__ import annotations

import datetime as _dt

import requests

from finance_mcp.cache import TTLCache

_BHAV_URL = ("https://archives.nseindia.com/products/content/"
             "sec_bhavdata_full_{d}.csv")
_HEADERS = {"User-Agent": "finance-mcp/0.1.0"}


def _dates() -> list[str]:
    out = []
    day = _dt.date.today()
    for _ in range(7):
        out.append(day.strftime("%d%m%Y"))
        day -= _dt.timedelta(days=1)
    return out


def _parse(text: str, symbol: str) -> float | None:
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return None
    head = [h.strip().upper() for h in lines[0].split(",")]
    sym_i = next((i for i, h in enumerate(head) if h == "SYMBOL"), None)
    del_i = next((i for i, h in enumerate(head)
                  if "DELIV" in h and ("PER" in h or "%" in h)), None)
    if sym_i is None or del_i is None:
        return None
    base = symbol.split(".")[0].upper()
    for line in lines[1:]:
        cols = [c.strip() for c in line.split(",")]
        if len(cols) > max(sym_i, del_i) and cols[sym_i].upper() == base:
            try:
                return float(cols[del_i])
            except ValueError:
                return None
    return None


def fetch_many(symbols: list[str], cache: TTLCache | None = None,
               max_days: int = 7) -> dict[str, tuple[float, str]]:
    """One bhavcopy download per day, all *symbols* extracted at once."""
    pending = {s.split(".")[0].upper(): s for s in symbols}
    found: dict[str, tuple[float, str]] = {}
    day = _dt.date.today()
    for _ in range(max_days):
        if not pending:
            break
        d = day.strftime("%d%m%Y")
        day -= _dt.timedelta(days=1)
        try:
            r = requests.get(_BHAV_URL.format(d=d), headers=_HEADERS,
                             timeout=20)
            if r.status_code != 200:
                continue
            lines = [l for l in r.text.splitlines() if l.strip()]
            if not lines:
                continue
            head = [h.strip().upper() for h in lines[0].split(",")]
            sym_i = next((i for i, h in enumerate(head) if h == "SYMBOL"),
                         None)
            del_i = next((i for i, h in enumerate(head)
                          if "DELIV" in h and ("PER" in h or "%" in h)),
                         None)
            if sym_i is None or del_i is None:
                continue
            for line in lines[1:]:
                cols = [c.strip() for c in line.split(",")]
                if len(cols) <= max(sym_i, del_i):
                    continue
                base = cols[sym_i].upper()
                if base in pending:
                    try:
                        pct = float(cols[del_i])
                    except ValueError:
                        continue
                    orig = pending.pop(base)
                    found[orig] = (pct, d)
                    if cache is not None:
                        cache.put("delivery", orig, pct, data_source=d)
        except Exception:
            continue
    return found


def fetch_delivery(symbol: str, cache: TTLCache | None = None) -> tuple[float, str]:
    """Return ``(delivery_pct, trading_date)`` for an NSE symbol."""
    if cache is not None:
        entry = cache.get("delivery", symbol)
        if entry is not None and not entry.stale and not entry.empty:
            return float(entry.value), str(entry.data_source)
    last_err: Exception | None = None
    for d in _dates():
        try:
            r = requests.get(_BHAV_URL.format(d=d), headers=_HEADERS,
                             timeout=20)
            if r.status_code != 200:
                continue
            pct = _parse(r.text, symbol)
            if pct is not None:
                if cache is not None:
                    cache.put("delivery", symbol, pct, data_source=d)
                return pct, d
        except Exception as e:
            last_err = e
            continue
    if cache is not None:
        cache.put_empty("delivery", symbol)
    raise ConnectionError(f"no delivery data for {symbol}"
                          + (f": {last_err}" if last_err else ""))
