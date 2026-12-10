"""Paper trading — mock loop that grades the factors with fake money.

Virtual ₹10,00,000. Auto-buy fires when a system pick's live price sits
in its buy zone (top-3 composite ≥ 0.05, no duplicate, no recent
stop-out, 0.75–2% capital sizing by confidence).
Every poll re-checks open positions: target → SELL win, stop → SELL
loss. Each fill stores the factor snapshot behind it, so closed trades
teach which factors predicted and which didn't. Files nothing to the
thesis ledger — this is the learning sandbox.
"""

from __future__ import annotations

import json
from pathlib import Path

_PAPER_PATH = Path(__file__).with_name("paper.json")
START_CASH = 1000000.0
SIZE_BY_CONFIDENCE = {"high": 2.0, "moderate": 1.5, "low": 0.75}
# Symbols stopped out within this window are not re-bought (avoids
# re-entering the same falling knife).
LOSS_COOLDOWN_DAYS = 10
# ponytail: stops are still fixed -8% / -6% bands, not volatility-scaled;
# high-beta names (STLTECH, CUPID, ...) can gap through. Upgrade path:
# compute ATR from price history in screener and pass a per-symbol stop.


def load_book(path: Path | None = None) -> dict:
    p = path or _PAPER_PATH
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        d.setdefault("cash", START_CASH)
        d.setdefault("positions", [])
        d.setdefault("auto_buy", True)
        return d
    except (OSError, ValueError):
        return {"cash": START_CASH, "positions": [],
                "auto_buy": True}


def save_book(book: dict, path: Path | None = None) -> None:
    p = path or _PAPER_PATH
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(book, indent=1), encoding="utf-8")
    tmp.replace(p)


def equity(book: dict, prices: dict[str, float]) -> float:
    """Cash + open market value at *prices* (missing = last px)."""
    total = float(book.get("cash", 0.0))
    for pos in book["positions"]:
        if pos["status"] != "open":
            continue
        total += pos["qty"] * prices.get(pos["instrument"],
                                         pos["buy_price"])
    return round(total, 2)


def open_position(book: dict, instrument: str, price: float, qty: float,
                  target: float, stop: float, snapshot: dict,
                  note: str = "") -> dict:
    """Buy paper. Raises ValueError on dupes or insufficient cash."""
    import datetime as _dt
    if any(p["status"] == "open" and p["instrument"] == instrument
           for p in book["positions"]):
        raise ValueError(f"already open: {instrument}")
    cost = round(qty * price, 2)
    if cost > book["cash"]:
        raise ValueError(f"need {cost}, have {book['cash']}")
    pos = {"id": f"P{len(book['positions']) + 1:03d}",
           "instrument": instrument, "qty": qty, "buy_price": price,
           "buy_date": _dt.date.today().isoformat(),
           "target": target, "stop": stop, "status": "open",
           "snapshot": snapshot, "note": note, "pnl": 0.0}
    book["cash"] = round(book["cash"] - cost, 2)
    book["positions"].append(pos)
    return pos


def evaluate(book: dict, prices: dict[str, float]) -> list[dict]:
    """Close what hit target/stop. Returns fills."""
    fills = []
    for pos in book["positions"]:
        if pos["status"] != "open" or pos["instrument"] not in prices:
            continue
        px = prices[pos["instrument"]]
        if px >= pos["target"]:
            outcome, exit_px = "WIN", pos["target"]
        elif px <= pos["stop"]:
            outcome, exit_px = "LOSS", pos["stop"]
        else:
            continue
        import datetime as _dt
        pnl = round((exit_px - pos["buy_price"]) * pos["qty"], 2)
        pos.update(status="closed", exit_price=exit_px,
                   outcome=outcome, pnl=pnl,
                   close_date=_dt.date.today().isoformat())
        book["cash"] = round(book["cash"] + pos["qty"] * exit_px, 2)
        fills.append({"id": pos["id"], "instrument": pos["instrument"],
                      "outcome": outcome, "pnl": pnl})
    return fills


def price_open(book: dict, prices: dict[str, float], fetch) -> None:
    """Give evaluate() a price for every open position not yet priced.

    Without this, evaluate() silently skips unpriced positions — they can
    never hit target/stop, never free a slot, and auto-buy starves.
    """
    for pos in book["positions"]:
        sym = pos["instrument"]
        if pos["status"] != "open" or sym in prices:
            continue
        try:
            prices[sym] = float(fetch(sym))
        except Exception:
            continue


def _band(composite: float) -> str:
    if composite >= 0.4:
        return "high"
    if composite >= 0.25:
        return "moderate"
    return "low"


def auto_buy(book: dict, picks: list[dict],
             prices: dict[str, float]) -> list[dict]:
    """Open top-3 qualifying picks. Size follows confidence band.

    Already-open instruments are dropped before the top-3 cut, so an
    open high-composite pick can't starve fresh candidates forever.
    """
    if not book.get("auto_buy", True):
        return []
    opened = []
    eq = equity(book, prices) or START_CASH
    open_syms = {p["instrument"] for p in book["positions"]
                 if p["status"] == "open"}
    import datetime as _dt
    cutoff = (_dt.date.today()
              - _dt.timedelta(days=LOSS_COOLDOWN_DAYS)).isoformat()
    loser_syms = {p["instrument"] for p in book["positions"]
                  if p.get("status") == "closed"
                  and p.get("outcome") == "LOSS"
                  and (p.get("close_date") or p.get("buy_date", ""))
                  >= cutoff}
    fresh = [p for p in picks
             if p.get("symbol", "") not in open_syms
             and p.get("symbol", "") not in loser_syms]
    ranked = sorted(fresh, key=lambda p: p.get("composite", 0),
                    reverse=True)[:3]
    for pick in ranked:
        plan = pick.get("plan", {})
        sym = pick.get("symbol", "")
        px = prices.get(sym)
        comp = pick.get("composite", 0)
        if not px or comp < 0.05:
            continue
        # 0.1% epsilon: plan bands are rounded to 2dp, live px carries
        # float dust — without it, dust above buy_high blocks real buys.
        if not (plan.get("buy_low", 0) * 0.999
                <= px <= plan.get("buy_high", 0) * 1.001):
            continue
        size_pct = SIZE_BY_CONFIDENCE[_band(comp)]
        qty = round((eq * size_pct / 100) / px, 4)
        try:
            opened.append(open_position(
                book, sym, px, qty, plan["target_low"], plan["invalidation"],
                {"composite": pick.get("composite"),
                 "factors": pick.get("factors", []),
                 "raw": pick.get("raw", {})},
                note="auto-buy"))
        except ValueError:
            continue
    return opened
