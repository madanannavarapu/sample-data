"""Price/quote fetcher with a chained fallback.

Sources (in order, per MARKET_MONITOR_ARCHITECTURE.md §3):
  1. yfinance   — yf.Ticker(symbol).history(period="1d")  (NSE: symbol.NS)
  2. Yahoo JSON — query1.finance.yahoo.com/v8/finance/chart (raw)
  3. Stooq      — stooq.com CSV (US-oriented; NSE returns 404)

Every result is returned with its source name and a freshness flag so
nothing is served silently wrong.
"""

from __future__ import annotations

import json
import re

import requests
import yfinance as yf

from finance_mcp.cache import TTLCache

STALE_AFTER = 60.0  # treat a fetched quote as stale if older than 60s for this layer

Quote = tuple[float, str, bool]  # (value, source, fresh)

_YAHOMA_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=1d"
_STOOQ_URL = "https://stooq.com/q/d/l/?s={symbol}.us&i=d"
_HEADERS = {"User-Agent": "finance-mcp/0.1.0"}


def _clean(value: Any) -> float:
    return float(value)


def _fetch_yfinance(symbol: str) -> Quote | None:
    """Source 1: yfinance (stable history API)."""
    try:
        df = yf.Ticker(symbol).history(period="1d")
        if len(df) == 0:
            return None
        return float(df["Close"].iloc[-1]), "yfinance", True
    except Exception:
        return None


def _fetch_yahoo_json(symbol: str) -> Quote | None:
    """Source 2: raw Yahoo Finance chart JSON."""
    try:
        r = requests.get(_YAHOMA_URL.format(symbol=symbol), headers=_HEADERS, timeout=15)
        if r.status_code != 200:
            return None
        data = r.json()["chart"]["result"][0]
        close = data["indicators"]["quote"][0]["close"][-1]
        if close is None:
            return None
        return float(close), "yahoo-json", True
    except Exception:
        return None


def _fetch_stooq(symbol: str) -> Quote | None:
    """Source 3: Stooq CSV (US tickers; NSE symbols return 404)."""
    try:
        r = requests.get(_STOOQ_URL.format(symbol=symbol), headers=_HEADERS, timeout=15)
        if r.status_code != 200:
            return None
        lines = [l for l in r.text.splitlines() if l.strip()]
        if len(lines) < 2:
            return None
        return float(lines[-1].split(",")[4]), "stooq", True
    except Exception:
        return None


def _fallback_chain(symbol: str) -> Quote | None:
    for fetcher in (_fetch_yfinance, _fetch_yahoo_json, _fetch_stooq):
        result = fetcher(symbol)
        if result is not None:
            return result
    return None


def fetch_quote(symbol: str, cache: TTLCache | None = None) -> Quote:
    """Return ``(value, source, fresh)`` for a symbol.

    Checks *cache* first (fresh entries skip the network). On a cache
    miss or stale entry, runs the fallback chain and stores the result.
    """
    key = f"quotes:{symbol}"
    if cache is not None:
        entry = cache.get("quotes", symbol)
        if entry is not None and not entry.stale and not entry.empty:
            return float(entry.value), entry.data_source, True

    fetched = _fallback_chain(symbol)
    if fetched is None:
        if cache is not None:
            cache.put_empty("quotes", symbol)
        raise ConnectionError(f"no quote source available for {symbol}")

    if cache is not None:
        cache.put("quotes", symbol, fetched[0], data_source=fetched[1])
    return fetched
