"""F&O sentiment gauge — put-call ratio from yfinance option chain.

Phase-3 scope (arch doc): sentiment gauge ONLY, never traded. PCR by
open interest on the nearest expiry: high PCR = crowded puts
(contrarian bullish), low PCR = crowded calls (contrarian bearish).
No chain available → honest empty, no gauge.
"""

from __future__ import annotations


def pcr(symbol: str) -> dict:
    """Return PCR gauge for nearest expiry with bands."""
    import yfinance as yf
    t = yf.Ticker(symbol)
    expiries = t.options or []
    if not expiries:
        return {"symbol": symbol, "available": False}
    ch = t.option_chain(expiries[0])
    calls, puts = ch.calls, ch.puts
    c_oi = float(calls["openInterest"].fillna(0).sum())
    p_oi = float(puts["openInterest"].fillna(0).sum())
    c_vol = float(calls["volume"].fillna(0).sum())
    p_vol = float(puts["volume"].fillna(0).sum())
    r_oi = round(p_oi / c_oi, 2) if c_oi else 0.0
    band = ("crowded puts · contrarian bullish" if r_oi > 1.2 else
            "crowded calls · contrarian bearish" if r_oi < 0.8 else
            "neutral")
    return {"symbol": symbol, "available": True, "expiry": expiries[0],
            "pcr_oi": r_oi,
            "pcr_vol": round(p_vol / c_vol, 2) if c_vol else 0.0,
            "band": band, "source": "yfinance-chain"}
