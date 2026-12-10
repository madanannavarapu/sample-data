"""Evidence summary — why-it-moved brief for one holding.

Facts first: today's move vs the NIFTY move (stock-specific share),
matched headlines, delivery context. Every paragraph states its
sources; a missing feed yields a flagged gap, never an invented cause.
"""

from __future__ import annotations


def summarize(symbol: str, price_fn, history_fn, news_fn,
              bench_fn) -> dict:
    """Build the brief. All data fns injected (tests use fakes)."""
    base = symbol.split(".")[0]
    out: dict = {"symbol": symbol, "move_pct": None, "bench_move_pct": None,
                 "specific_share_pct": None, "headlines": [],
                 "delivery_pct": None, "gaps": [], "lede": ""}
    try:
        bars = history_fn(symbol)
        if len(bars) >= 2 and bars[-2]["close"]:
            out["move_pct"] = round(
                (bars[-1]["close"] - bars[-2]["close"])
                / bars[-2]["close"] * 100, 2)
    except Exception:
        pass
    try:
        bb = bench_fn()
        if len(bb) >= 2 and bb[-2]["close"]:
            out["bench_move_pct"] = round(
                (bb[-1]["close"] - bb[-2]["close"])
                / bb[-2]["close"] * 100, 2)
    except Exception:
        pass
    if out["move_pct"] is None:
        out["gaps"].append("no price history")
    if out["bench_move_pct"] is None:
        out["gaps"].append("no benchmark")
    if out["move_pct"] is not None and out["bench_move_pct"] is not None:
        if out["move_pct"]:
            share = ((abs(out["move_pct"]) - abs(out["bench_move_pct"]))
                     / abs(out["move_pct"]) * 100)
            out["specific_share_pct"] = round(max(0.0, share), 0)
    try:
        items = news_fn(base)[:3]
        out["headlines"] = [{"title": i.title, "source": i.source}
                            for i in items]
    except Exception:
        pass
    if not out["headlines"]:
        out["gaps"].append("no headlines")
    out["lede"] = _lede(out)
    return out


def _lede(o: dict) -> str:
    if o["move_pct"] is None:
        return f"{o['symbol']}: no price data — nothing to explain."
    s = f"{o['symbol']} moved {o['move_pct']:+.2f}%"
    if o["bench_move_pct"] is not None:
        s += (f" vs NIFTY {o['bench_move_pct']:+.2f}%"
              f" — {o['specific_share_pct']:.0f}% of it stock-specific")
    if o["headlines"]:
        s += f"; {len(o['headlines'])} matched headline(s)"
    if o["gaps"]:
        s += f" (gaps: {', '.join(o['gaps'])})"
    return s + "."
