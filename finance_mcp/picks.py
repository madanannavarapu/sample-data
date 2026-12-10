"""System picks — the engine does the whole workup, user files nothing.

For each top symbol: full 16-factor blend (live inputs where feeds
answer, labeled model defaults elsewhere), composite rank, and a
proposed trade plan from FIXED, page-stated rules. Picks are proposals:
nothing touches the ledger until the user hits adopt, keeping the
measured record honest.
"""

from __future__ import annotations

import datetime as _dt

from finance_mcp.cache import TTLCache
from finance_mcp.factors import FactorEngine
from finance_mcp.ranking import RankingEngine
from finance_mcp.thesis import capture_thesis

PLAN_RULES = ("stocks: buy live±3% · target +15/+25% · invalidation −8% · "
              "hold 6M · confidence from composite (≥0.4 high, "
              "≥0.25 moderate, else low)")
FUND_RULES = ("funds: buy NAV±1% · target +12/+18% · invalidation −6% · "
              "hold 1Y · confidence from composite (same bands)")
HOLD_DAYS = {"6M": 180, "1Y": 365}


def review_by(hold: str, today: str | None = None) -> str:
    """Date to review the call by (hold end). Level, not a prophecy."""
    import datetime as _dt
    base = _dt.date.fromisoformat(today) if today else _dt.date.today()
    return (base + _dt.timedelta(days=HOLD_DAYS.get(hold, 180))).isoformat()


def confidence_for(composite: float) -> str:
    if composite >= 0.4:
        return "high"
    if composite >= 0.25:
        return "moderate"
    return "low"


def propose_plan(symbol: str, price: float, composite: float,
                atr: float | None = None) -> dict:
    """Transparent plan math from fixed rules. Pure, testable.

    Stop is volatility-scaled when ATR is available (2x ATR, clamped
    4-12%), otherwise the fixed -8% band.
    """
    buy_low = round(price * 0.97, 2)
    buy_high = round(price * 1.0, 2)
    target_low = round(price * 1.15, 2)
    target_high = round(price * 1.25, 2)
    if atr and atr > 0:
        stop = price - 2.0 * atr
        stop = max(price * 0.88, min(price * 0.96, stop))
    else:
        stop = price * 0.92
    invalidation = round(stop, 2)
    t = capture_thesis(
        instrument=symbol, direction="▲ UP",
        buy_low=buy_low, buy_high=buy_high,
        target_low=target_low, target_high=target_high,
        hold_duration="6M", invalidation=invalidation,
        confidence_bucket=confidence_for(composite),
        drivers="system-pick", evidence="auto-workup",
        current_price=price,
    )
    return {"buy_low": buy_low, "buy_high": buy_high,
            "target_low": target_low, "target_high": target_high,
            "invalidation": invalidation,
            "expected_down_pct": t.expected_down_pct,
            "risk_reward": t.risk_reward,
            "position_size": t.position_size,
            "confidence_bucket": t.confidence_bucket,
            "hold_duration": "6M",
            "review_by": review_by("6M"),
            "rules": PLAN_RULES}


def propose_fund_plan(code: int, nav: float, composite: float) -> dict:
    """Same-rules treatment for funds, gentler bands (NAV moves slower)."""
    buy_low = round(nav * 0.99, 4)
    buy_high = round(nav * 1.0, 4)
    target_low = round(nav * 1.12, 4)
    target_high = round(nav * 1.18, 4)
    invalidation = round(nav * 0.94, 4)
    t = capture_thesis(
        instrument=f"NAV:{code}", direction="▲ UP",
        buy_low=buy_low, buy_high=buy_high,
        target_low=target_low, target_high=target_high,
        hold_duration="1Y", invalidation=invalidation,
        confidence_bucket=confidence_for(composite),
        drivers="system-pick-fund", evidence="auto-workup",
        current_price=nav,
    )
    return {"buy_low": buy_low, "buy_high": buy_high,
            "target_low": target_low, "target_high": target_high,
            "invalidation": invalidation,
            "expected_down_pct": t.expected_down_pct,
            "risk_reward": t.risk_reward,
            "position_size": t.position_size,
            "confidence_bucket": t.confidence_bucket,
            "hold_duration": "1Y",
            "review_by": review_by("1Y"),
            "rules": FUND_RULES}


def fund_workup(code: int, bars: list[dict]) -> dict:
    """Composite for a fund from NAV momentum + trend. Pure."""
    if len(bars) < 30:
        raise ValueError("need 30+ bars")
    first, last = bars[0]["close"], bars[-1]["close"]
    ret = (last - first) / first * 100 if first else 0.0
    closes = [b["close"] for b in bars]
    ma50 = sum(closes[-50:]) / 50 if len(closes) >= 50 else sum(closes) / len(closes)
    trend = 0.3 if last > ma50 else -0.3
    comp = round(max(-1.0, min(1.0, ret / 30.0)) * 0.6 + trend * 0.4, 3)
    return {"composite": comp, "confidence": confidence_for(comp),
            "ret_pct": round(ret, 1),
            "monitored_days": (bars[-1]["date"], bars[0]["date"])}


_POS_WORDS = {"gain", "gains", "rise", "rises", "surge", "beat", "beats",
              "growth", "profit", "strong", "upgrade", "record", "buy",
              "bullish", "wins", "approval"}
_NEG_WORDS = {"fall", "falls", "drop", "loss", "losses", "miss", "weak",
              "downgrade", "sell", "bearish", "slump", "decline", "warning",
              "probe", "fraud", "fine", "penalty"}
_NEWS_CACHE = TTLCache()


def _cross_section(board: list[dict]) -> dict[str, dict]:
    """Rank momentum/trend against the candidate set, not absolute bands."""
    rets = [float(r.get("ret_3m_pct", 0.0)) for r in board]
    trend_vals = [float(r["pct_above_200dma"])
                  if r.get("pct_above_200dma") is not None else 0.0
                  for r in board]
    n = len(rets) or 1
    out = {}
    for r, tv in zip(board, trend_vals):
        v = float(r.get("ret_3m_pct", 0.0))
        below = sum(x < v for x in rets)
        equal = sum(x == v for x in rets)
        t_below = sum(x < tv for x in trend_vals)
        t_equal = sum(x == tv for x in trend_vals)
        out[r["symbol"]] = {
            "momentum_pctile": round((below + 0.5 * equal) / n, 3),
            "trend_score": round(2 * (t_below + 0.5 * t_equal) / n - 1, 3)}
    return out


def _sector_rs(board: list[dict]) -> dict[str, float]:
    """Sector's 3m return vs the board's average, scaled to -1..+1."""
    groups: dict[str, list[float]] = {}
    for r in board:
        sec = r.get("sector")
        if sec:
            groups.setdefault(str(sec), []).append(
                float(r.get("ret_3m_pct", 0.0)))
    means = {k: sum(v) / len(v) for k, v in groups.items()}
    overall = sum(means.values()) / len(means) if means else 0.0
    return {k: round(max(-1.0, min(1.0, (v - overall) / 20.0)), 3)
            for k, v in means.items()}


def _regime() -> str:
    """Nifty 50 vs its 200DMA — bull / neutral / bear."""
    try:
        import yfinance as yf
        s = yf.Ticker("^NSEI").history(period="1y")["Close"].dropna()
        if len(s) < 200:
            return "neutral"
        last, ma = float(s.iloc[-1]), float(s.rolling(200).mean().iloc[-1])
        if last > ma * 1.02:
            return "bull"
        if last < ma * 0.98:
            return "bear"
        return "neutral"
    except Exception:
        return "neutral"


def _news_tone(symbol: str) -> float:
    """Headline word balance from Google News RSS — no LLM, no fake tone."""
    from finance_mcp.news import fetch_news
    try:
        items = fetch_news(symbol.split(".")[0], cache=_NEWS_CACHE)
    except Exception:
        return 0.0
    if not items:
        return 0.0
    pos = neg = 0
    for item in items:
        for word in item.title.lower().replace(",", " ").split():
            pos += word in _POS_WORDS
            neg += word in _NEG_WORDS
    return round(max(-1.0, min(1.0, (pos - neg) / len(items))), 3)


def _days_to_catalyst(symbol: str) -> int:
    """Days to the next earnings date; 999 when unknown or in the past."""
    try:
        import yfinance as yf
        cal = yf.Ticker(symbol).calendar or {}
        d = cal.get("Earnings Date") if isinstance(cal, dict) else None
        if isinstance(d, (list, tuple)) and d:
            d = d[0]
        if d is None:
            return 999
        d = d.date() if hasattr(d, "date") else _dt.datetime.strptime(
            str(d)[:10], "%Y-%m-%d").date()
        days = (d - _dt.date.today()).days
        return days if 0 <= days <= 365 else 999
    except Exception:
        return 999


def quick_picks(board: list[dict], prices: dict[str, float],
                delivery: dict | None = None,
                deals: dict | None = None,
                live: bool = False) -> list[dict]:
    """Lean picks for the poller.

    ``live=True`` feeds regime / news / earnings / sector-relative factors
    from free sources; default keeps the offline path for tests.
    """
    candidates = board[:10]
    xs = _cross_section(candidates) if live else {}
    srs = _sector_rs(board) if live else {}
    regime = _regime() if live else "neutral"
    out = []
    for r in candidates:
        sym = r["symbol"]
        px = prices.get(sym)
        if not px:
            continue
        # Plan off the sweep's reference price, not the live price, so
        # the buy zone only fills on an actual dip (live <= ref, >= ref-3%).
        ref_px = r.get("price") or px
        snap = {"returns_3m": r.get("ret_3m_pct", 0.0),
                "above_200dma": r.get("above_200dma") is True,
                "regime": "neutral", "days_to_catalyst": 999,
                "pe": r.get("pe", 25.0), "roe": r.get("roe", 15.0),
                "sector_rs": 0.0,
                "volume_z": r.get("volume_z", 0.0),
                "news_tone": 0.0,
                "analyst_revisions": 0, "fiis": 0,
                "volatility": r.get("volatility", 20.0),
                "insider_buying": sym in (deals or {}),
                "delivery_pct": (delivery or {}).get(sym, (50.0, ""))[0],
                "mf_consistency": 0.5, "event_risk_pass": True, "_n": 1}
        if live:
            snap.update({"regime": regime,
                         "days_to_catalyst": _days_to_catalyst(sym),
                         "sector_rs": srs.get(r.get("sector"), 0.0),
                         "news_tone": _news_tone(sym)})
            snap.update(xs.get(sym, {}))
        w = workup(sym.split(".")[0], snap)
        plan = propose_plan(sym.split(".")[0], float(ref_px), w["composite"],
                           atr=r.get("atr"))
        plan["live_price"] = float(px)
        out.append({"symbol": sym, "composite": w["composite"],
                    "factors": w["factors"], "plan": plan, "raw": snap})
    return out


def workup(symbol: str, snapshot: dict) -> dict:
    """Full 16-factor breakdown + composite. Pure given snapshot."""
    engine = FactorEngine()
    results = engine.compute(dict(snapshot))
    comp = RankingEngine().rank("pick", symbol, results, "low")
    return {"factors": [{"name": r.name, "score": round(r.score, 3)}
                        for r in results],
            "composite": round(comp.composite_score, 3),
            "alert_level": comp.alert_level,
            "confidence": confidence_for(comp.composite_score)}
