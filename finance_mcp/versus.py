"""Versus — our 18 factors vs Laya (and Jev) in a logged shootout.

Each bout: our composite for a symbol plus Laya's independent verdict
on the same factor state (choice question, one forward pass), plus
Jev's governance classification of the analysis task. Everything is
appended to versus.jsonl. Resolution is manual (one click per side
when the outcome is known) because only the user knows when a call
has settled — same honesty rule as the thesis ledger.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from pathlib import Path

from ai_execution_gateway.client import GatewayClient

_LOG_PATH = Path(__file__).with_name("versus.jsonl")
LAYA_TIMEOUT_S = 600.0


def _log_path(path: Path | None = None) -> Path:
    return path or _LOG_PATH


def run_bout(symbol: str, factors: list[dict], composite: float,
             client=None, timeout_s: float = LAYA_TIMEOUT_S,
             path: Path | None = None) -> dict:
    """Run one bout. client injectable (tests pass a fake)."""
    bout = {"id": "V" + uuid.uuid4().hex[:8], "ts": time.time(),
            "symbol": symbol, "ours": round(composite, 3),
            "factors": factors, "laya": None, "jev": None,
            "ours_hit": None, "laya_hit": None}
    own = False
    if client is None:
        client = GatewayClient()
        own = True
    try:
        bout.update(_async_bout(client, symbol, factors, timeout_s))
    finally:
        if own:
            try:
                asyncio.run(client.close())
            except Exception:
                pass
    with _log_path(path).open("a", encoding="utf-8") as f:
        f.write(json.dumps(bout, ensure_ascii=True) + "\n")
    return bout


def _async_bout(client, symbol: str, factors: list[dict],
                timeout_s: float) -> dict:
    async def _go():
        await client.connect()
        state = {"symbol": symbol,
                 "factors": {f["name"]: f["score"] for f in factors}}
        questions = {"direction": {
            "type": "choice",
            "instructions": (
                "Given these 16 equity factor scores (-1 bearish to "
                "+1 bullish) for an Indian stock, pick the most likely "
                "3-month direction.",
            ),
            "criteria": ["bullish", "bearish", "neutral"],
        }}
        laya, jev = None, None
        try:
            res = await asyncio.wait_for(
                client._laya().call_tool(
                    "laya_predict",
                    arguments={"state": state, "questions": questions},
                    read_timeout_seconds=timeout_s),
                timeout=timeout_s)
            laya = GatewayClient._parse_mcp_result(res)
        except Exception as e:
            laya = {"error": f"{type(e).__name__}: {e}"}
        try:
            jev = await asyncio.wait_for(
                client.jev_classify(
                    f"Independent market verdict for {symbol} "
                    f"from 16 factor scores", symbol),
                timeout=60.0)
        except Exception as e:
            jev = {"error": f"{type(e).__name__}: {e}"}
        return {"laya": laya, "jev": jev}
    return asyncio.run(_go())


def list_bouts(path: Path | None = None) -> list[dict]:
    p = _log_path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def resolve_bout(bout_id: str, ours_hit: bool | None = None,
                 laya_hit: bool | None = None,
                 path: Path | None = None) -> bool:
    """Mark a bout resolved. Returns False if id unknown."""
    p = _log_path(path)
    rows, found = [], False
    for b in list_bouts(p):
        if b["id"] == bout_id:
            found = True
            if ours_hit is not None:
                b["ours_hit"] = ours_hit
            if laya_hit is not None:
                b["laya_hit"] = laya_hit
        rows.append(b)
    if found:
        p.write_text("\n".join(json.dumps(r, ensure_ascii=True)
                               for r in rows) + "\n", encoding="utf-8")
    return found


def score(path: Path | None = None) -> dict:
    """Hit-rates per side over resolved bouts."""
    ours = [b for b in list_bouts(path) if b.get("ours_hit") is not None]
    laya = [b for b in list_bouts(path) if b.get("laya_hit") is not None]
    def _rate(rows, key):
        return (round(sum(1 for b in rows if b[key]) / len(rows) * 100, 1)
                if rows else 0.0)
    return {
        "bouts": len(list_bouts(path)),
        "ours": {"n": len(ours), "hit_rate": _rate(ours, "ours_hit")},
        "laya": {"n": len(laya), "hit_rate": _rate(laya, "laya_hit")},
    }
