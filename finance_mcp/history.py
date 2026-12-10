"""Price history store — flat CSV, one row per symbol per day.

Appends closes on every poller cycle and backfills recent daily bars
from yfinance on demand. Series power the /charts SVG page. Same
storage doctrine as the ledger (§12): flat files only, human-readable.
"""

from __future__ import annotations

import csv
import datetime as _dt
from pathlib import Path

HISTORY_CSV = "history.csv"
HEADER = ["date", "symbol", "close", "source"]


def _path() -> Path:
    return Path(HISTORY_CSV)


def _today() -> str:
    return _dt.date.today().isoformat()


def record(symbol: str, close: float, source: str = "",
           date: str | None = None) -> bool:
    """Append one daily bar. Returns False if that symbol+date exists."""
    p = _path()
    day = date or _today()
    if p.exists():
        with p.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("date") == day and row.get("symbol") == symbol:
                    return False
    new = not p.exists()
    with p.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(HEADER)
        w.writerow([day, symbol, close, source])
    return True


def series(symbol: str, days: int = 90) -> list[dict]:
    """Last *days* bars for *symbol*, oldest first. Empty when unknown."""
    p = _path()
    if not p.exists():
        return []
    rows = [r for r in csv.DictReader(p.open(encoding="utf-8"))
            if r.get("symbol") == symbol]
    rows.sort(key=lambda r: r.get("date", ""))
    out = []
    for r in rows[-days:]:
        try:
            out.append({"date": r["date"], "close": float(r["close"]),
                        "source": r.get("source", "")})
        except (ValueError, TypeError, KeyError):
            continue
    return out


def breadth(symbols: list[str]) -> dict:
    """Advance/decline across *symbols* from stored bars.

    Candidate factor #17: counts symbols whose last close beats the
    previous one. Needs ≥2 bars per symbol; symbols without history
    are reported, never guessed.
    """
    adv = dec = flat = 0
    missing = []
    for s in symbols:
        bars = series(s, days=2)
        if len(bars) < 2:
            missing.append(s)
            continue
        if bars[-1]["close"] > bars[-2]["close"]:
            adv += 1
        elif bars[-1]["close"] < bars[-2]["close"]:
            dec += 1
        else:
            flat += 1
    n = adv + dec + flat
    return {"advances": adv, "declines": dec, "unchanged": flat,
            "counted": n, "missing": missing,
            "ratio": round(adv / n, 3) if n else 0.0}


def seasonality(symbol: str) -> dict:
    """Avg per-month % move from stored bars (candidate factor #18).

    Honest about thin samples: every month carries its n. Few bars →
    weak signal, shown as-is.
    """
    bars = series(symbol, days=365)
    months: dict[str, list[float]] = {}
    for i in range(1, len(bars)):
        prev, cur = bars[i - 1]["close"], bars[i]["close"]
        if prev:
            m = bars[i]["date"][:7]
            months.setdefault(m, []).append((cur - prev) / prev * 100)
    out = {m: {"avg_pct": round(sum(v) / len(v), 2), "n": len(v)}
           for m, v in sorted(months.items())}
    return {"symbol": symbol, "months": out, "bars": len(bars)}


def stats(symbol: str, days: int = 365,
          benchmark: list[dict] | None = None) -> dict:
    """CAGR, alpha vs benchmark, max drawdown, best/worst month.

    Annualized by actual span (no fake 1Y scaling on 3-month data).
    """
    import datetime as _dt
    bars = series(symbol, days=days)
    if len(bars) < 2:
        return {"symbol": symbol, "available": False}
    closes = [b["close"] for b in bars]
    span_days = (_dt.date.fromisoformat(bars[-1]["date"])
                 - _dt.date.fromisoformat(bars[0]["date"])).days or 1
    total = (closes[-1] - closes[0]) / closes[0] if closes[0] else 0.0
    cagr = (1 + total) ** (365.0 / span_days) - 1 if total > -1 else -1.0
    peak, maxdd = closes[0], 0.0
    for c in closes:
        peak = max(peak, c)
        maxdd = min(maxdd, (c - peak) / peak if peak else 0.0)
    months: dict[str, list[float]] = {}
    for i in range(1, len(bars)):
        m = bars[i]["date"][:7]
        months.setdefault(m, []).append(
            (bars[i]["close"] - bars[i - 1]["close"]) / bars[i - 1]["close"]
            * 100 if bars[i - 1]["close"] else 0.0)
    mavgs = {m: sum(v) / len(v) for m, v in months.items()}
    alpha = None
    if benchmark and len(benchmark) >= 2:
        b0, b1 = benchmark[0]["close"], benchmark[-1]["close"]
        if b0:
            alpha = round(total * 100 - (b1 - b0) / b0 * 100, 1)
    return {"symbol": symbol, "available": True,
            "span_days": span_days, "bars": len(bars),
            "total_pct": round(total * 100, 1),
            "cagr_pct": round(cagr * 100, 1),
            "max_dd_pct": round(maxdd * 100, 1),
            "alpha_vs_bench": alpha,
            "best_month": max(mavgs, key=mavgs.get) if mavgs else None,
            "worst_month": min(mavgs, key=mavgs.get) if mavgs else None}


def volume_z(symbol: str, window: int = 20) -> dict:
    """Unusual-volume signal: today's volume in σ vs trailing mean.

    Returns {z, verdict}. Needs 5+ daily bars; Yahoo has no volume for
    NAV series — those honestly report unavailable.
    """
    import yfinance as yf
    df = yf.Ticker(symbol).history(period="1mo")
    if len(df) < 5 or "Volume" not in df.columns:
        return {"available": False}
    vols = df["Volume"].dropna()
    if len(vols) < 5 or vols.std() == 0:
        return {"available": False}
    z = round((float(vols.iloc[-1]) - float(vols.mean())) / float(vols.std()), 1)
    verdict = ("unusual" if abs(z) >= 2 else "elevated" if abs(z) >= 1
               else "normal")
    return {"available": True, "z": z, "verdict": verdict}


def window_return(symbol: str, days: int) -> dict:
    """% move over the last *days* from stored bars. Honest span note."""
    bars = series(symbol, days=days)
    if len(bars) < 2 or not bars[0]["close"]:
        return {"available": False}
    ret = ((bars[-1]["close"] - bars[0]["close"]) / bars[0]["close"] * 100)
    return {"available": True, "ret_pct": round(ret, 1),
            "span": f"{bars[0]['date']}→{bars[-1]['date']}",
            "bars": len(bars)}


def backfill_nav(scheme_code: int, max_bars: int = 90) -> int:
    """Store recent NAV history from the mfapi mirror. Returns count."""
    import requests
    r = requests.get(f"https://api.mfapi.in/mf/{scheme_code}",
                     headers={"User-Agent": "finance-mcp/0.1.0"}, timeout=20)
    if r.status_code != 200:
        raise ConnectionError(f"NAV history HTTP {r.status_code}")
    data = r.json().get("data", [])
    n = 0
    for row in data[-max_bars:]:
        try:
            d, m, y = row["date"].split("-")
            if record(f"NAV:{scheme_code}", float(row["nav"]), "amfi-backfill",
                      date=f"{y}-{m}-{d}"):
                n += 1
        except (ValueError, TypeError, KeyError):
            continue
    return n


def backfill(symbol: str, period: str = "3mo") -> int:
    """Pull recent daily bars from yfinance into the store. Returns count."""
    import yfinance as yf
    df = yf.Ticker(symbol).history(period=period)
    if len(df) == 0:
        return 0
    n = 0
    for ts, row in df.iterrows():
        try:
            day = ts.date().isoformat()
            if record(symbol, float(row["Close"]), "yfinance-backfill",
                      date=day):
                n += 1
        except (ValueError, TypeError, KeyError):
            continue
    return n
