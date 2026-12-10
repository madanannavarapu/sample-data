"""User-set alerts — price levels, day moves, event reminders.

The mock's armed rules ("Reliance below ₹2,800 → tell me"). Stored in
flat useralerts.json. Evaluated every poller cycle; a rule fires once
per day (no spam), and every evaluation records what it saw.
"""

from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path

_RULES_PATH = Path(__file__).with_name("useralerts.json")


def load_rules(path: Path | None = None) -> dict:
    p = path or _RULES_PATH
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        fired = []
        for f in d.get("fired", []):
            if isinstance(f, dict) and "rule_id" in f:
                fired.append(f)
            elif isinstance(f, str) and ":" in f:
                rid, day = f.rsplit(":", 1)
                fired.append({"rule_id": rid, "kind": "", "message": "",
                              "day": day})
        return {"rules": d.get("rules", []), "fired": fired}
    except (OSError, ValueError):
        return {"rules": [], "fired": []}


def save_store(store: dict, path: Path | None = None) -> None:
    p = path or _RULES_PATH
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(store, indent=1), encoding="utf-8")
    tmp.replace(p)


def add_rule(store: dict, kind: str, symbol: str = "",
             level: float | None = None, note: str = "") -> dict:
    """Add a rule. kinds: price_below, price_above, daymove, event."""
    if kind not in ("price_below", "price_above", "daymove", "event"):
        raise ValueError(f"unknown rule kind '{kind}'")
    rid = f"R{len(store['rules']) + 1:03d}"
    rule = {"id": rid, "kind": kind, "symbol": symbol.strip().upper(),
            "level": level, "note": note.strip(),
            "created": _dt.date.today().isoformat()}
    store["rules"].append(rule)
    return rule


def remove_rule(store: dict, rid: str) -> bool:
    before = len(store["rules"])
    store["rules"] = [r for r in store["rules"] if r["id"] != rid]
    return len(store["rules"]) < before


def evaluate(store: dict, prices: dict[str, float],
             moves: dict[str, float], today: str | None = None) -> list[dict]:
    """Fire due rules once per day. Pure given prices + day moves."""
    day = today or _dt.date.today().isoformat()
    seen = {f"{f['rule_id']}:{f['day']}" for f in store["fired"]
            if isinstance(f, dict)}
    fired = []
    for r in store["rules"]:
        key = f"{r['id']}:{day}"
        if key in seen:
            continue
        hit, msg = False, ""
        sym = r.get("symbol", "")
        if r["kind"] in ("price_below", "price_above") and sym in prices:
            px, lv = prices[sym], float(r["level"] or 0)
            if r["kind"] == "price_below" and px <= lv:
                hit, msg = True, f"{sym} at {px} ≤ {lv}"
            if r["kind"] == "price_above" and px >= lv:
                hit, msg = True, f"{sym} at {px} ≥ {lv}"
        elif r["kind"] == "daymove" and sym in moves:
            if abs(moves[sym]) >= float(r["level"] or 5):
                hit, msg = True, f"{sym} moved {moves[sym]:+.1f}% today"
        elif r["kind"] == "event":
            if r.get("level") and str(r["level"]) <= day:
                hit, msg = True, f"event due: {r.get('note', sym)}"
        if hit:
            rec = {"rule_id": r["id"], "kind": r["kind"],
                   "message": msg, "day": day}
            store["fired"].append(rec)
            fired.append(rec)
    return fired
