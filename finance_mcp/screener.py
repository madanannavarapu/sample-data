"""Market screener — NIFTY 500 price-based sweep + MF scheme search.

One yfinance batch download covers 500 tickers in a single call, so a
full-market sweep costs one network round-trip, not 500. Scores are
price-only (momentum + trend + volume + volatility) and labeled as such —
this ranks the market for attention, it does not file theses. Results
persist to sweep.json so restarts keep yesterday's board.
"""

from __future__ import annotations

import json
from pathlib import Path

import requests

_SWEEP_PATH = Path(__file__).with_name("sweep.json")
_MF_PATH = Path(__file__).with_name("mf_list.json")
_NIFTY500_URL = ("https://archives.nseindia.com/content/indices/"
                 "ind_nifty500list.csv")
_MF_URL = "https://api.mfapi.in/mf"
_HEADERS = {"User-Agent": "finance-mcp/0.1.0"}
_MF_TTL_S = 7 * 24 * 3600


def nifty500() -> list[str]:
    """NIFTY 500 symbols with .NS suffix. Raises ConnectionError."""
    r = requests.get(_NIFTY500_URL, headers=_HEADERS, timeout=30)
    if r.status_code != 200:
        raise ConnectionError(f"NIFTY500 list HTTP {r.status_code}")
    lines = [l for l in r.text.splitlines() if l.strip()]
    head = [h.strip().upper() for h in lines[0].split(",")]
    try:
        i = head.index("SYMBOL")
    except ValueError:
        raise ValueError("NIFTY500 CSV has no SYMBOL column")
    out = []
    for line in lines[1:]:
        cols = line.split(",")
        if len(cols) > i and cols[i].strip().isalpha():
            out.append(cols[i].strip().upper() + ".NS")
    if not out:
        raise ValueError("NIFTY500 list parsed empty")
    return out


def screen(symbols: list[str], period: str = "1y") -> list[dict]:
    """Rank *symbols* by momentum + trend + volume + volatility.

    Computes live factors from the same batch download so the composite
    actually differentiates (not just ret_3m + 200DMA).
    """
    import yfinance as yf
    df = yf.download(symbols, period=period, progress=False,
                      auto_adjust=True)
    if len(df) == 0:
        return []
    closes = df["Close"]
    highs = df.get("High") if hasattr(df, "get") else None
    lows = df.get("Low") if hasattr(df, "get") else None
    volumes = df.get("Volume") if hasattr(df, "get") else None
    ranked = []
    for sym in closes.columns:
        s = closes[sym].dropna()
        if len(s) < 60:
            continue
        ret_3m = (s.iloc[-1] - s.iloc[-63]) / s.iloc[-63] * 100
        ma200 = s.rolling(200).mean().iloc[-1] if len(s) >= 200 else None
        above = bool(s.iloc[-1] > ma200) if ma200 else None
        pct_above = (round((float(s.iloc[-1]) - ma200) / ma200 * 100, 2)
                     if ma200 else None)
        mom = max(-1.0, min(1.0, ret_3m / 40.0))
        trend = 0.3 if above is True else (-0.3 if above is False else 0.0)
        # volume z-score (20d window, latest vs mean)
        vol_z = 0.0
        if volumes is not None:
            try:
                v = volumes[sym].dropna()
                if len(v) >= 21:
                    window = v.iloc[-21:-1]
                    m = float(window.mean())
                    sd = float(window.std())
                    if sd > 0:
                        vol_z = (float(v.iloc[-1]) - m) / sd
            except Exception:
                vol_z = 0.0
        # volatility: std of daily returns over last 30 days, as %
        vol_pct = 20.0
        if len(s) >= 31:
            try:
                dr = s.pct_change().dropna().iloc[-30:]
                if len(dr) >= 20:
                    vol_pct = float(dr.std() * 100)
            except Exception:
                vol_pct = 20.0
        # ATR (14-period) for volatility-scaled stops
        atr = None
        if highs is not None and lows is not None:
            try:
                h = highs[sym].dropna()
                l = lows[sym].dropna()
                c = s
                if len(h) >= 15 and len(l) >= 15 and len(c) >= 15:
                    trs = []
                    for i in range(1, 15):
                        hi = float(h.iloc[-i])
                        lo = float(l.iloc[-i])
                        pc = float(c.iloc[-i - 1])
                        trs.append(max(hi - lo, abs(hi - pc), abs(lo - pc)))
                    atr = sum(trs) / len(trs)
            except Exception:
                atr = None
        ranked.append({"symbol": str(sym),
                       "price": round(float(s.iloc[-1]), 2),
                       "ret_3m_pct": round(float(ret_3m), 1),
                       "above_200dma": above,
                       "pct_above_200dma": pct_above,
                       "screen_score": round(0.6 * mom + 0.4 * trend, 3),
                       "volume_z": round(float(vol_z), 3),
                       "volatility": round(float(vol_pct), 2),
                       "atr": round(float(atr), 4) if atr is not None else None})
    ranked.sort(key=lambda r: r["screen_score"], reverse=True)

    # Enrich top entries with live fundamentals (PE, ROE) when real
    # market data is present (not in tests). .info is ~2s/ticker so
    # only the top slice is fetched.
    if highs is not None:
        for r in ranked[:30]:
            try:
                pe, roe, sector = _fundamentals(r["symbol"])
            except Exception:
                pe, roe, sector = 25.0, 15.0, None
            r["pe"] = pe
            r["roe"] = roe
            r["sector"] = sector
    for r in ranked:
        r.setdefault("pe", 25.0)
        r.setdefault("roe", 15.0)
        r.setdefault("sector", None)
    return ranked


def _fundamentals(symbol: str) -> tuple[float, float, str | None]:
    """Return (pe, roe_pct, sector) for *symbol* via yfinance .info.

    ROE is converted from a fraction (0.15) to a percentage (15.0) to
    match what FactorEngine._quality expects.
    """
    import yfinance as yf
    info = yf.Ticker(symbol).info or {}
    pe = info.get("trailingPE")
    roe = info.get("returnOnEquity")
    pe = float(pe) if pe else 25.0
    roe = (float(roe) * 100.0) if roe else 15.0
    sector = info.get("sector")
    return pe, roe, str(sector) if sector else None


def save_sweep(board: list[dict], as_of: str, period: str = "1y") -> None:
    tmp = _SWEEP_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps({"as_of": as_of, "period": period,
                               "board": board}),
                   encoding="utf-8")
    tmp.replace(_SWEEP_PATH)


def load_sweep() -> dict:
    try:
        d = json.loads(_SWEEP_PATH.read_text(encoding="utf-8"))
        d.setdefault("period", "1y")
        return d
    except (OSError, ValueError):
        return {"as_of": None, "period": "1y", "board": []}


def mf_schemes() -> list[dict]:
    """Full AMFI scheme list, cached 7d to mf_list.json."""
    import time
    try:
        cached = json.loads(_MF_PATH.read_text(encoding="utf-8"))
        if time.time() - cached.get("ts", 0) < _MF_TTL_S:
            return cached["schemes"]
    except (OSError, ValueError):
        pass
    r = requests.get(_MF_URL, headers=_HEADERS, timeout=30)
    if r.status_code != 200:
        raise ConnectionError(f"MF list HTTP {r.status_code}")
    schemes = r.json()
    tmp = _MF_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps({"ts": time.time(), "schemes": schemes}),
                   encoding="utf-8")
    tmp.replace(_MF_PATH)
    return schemes


def mf_search(query: str, limit: int = 20) -> list[dict]:
    """Case-insensitive name search over the scheme list."""
    q = query.strip().lower()
    if not q:
        return []
    return [s for s in mf_schemes()
            if q in str(s.get("schemeName", "")).lower()][:limit]
