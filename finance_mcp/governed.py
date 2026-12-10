"""Governed decisions — Jev audits, Laya decides, ledger judges.

Pipeline (approved after 3/3 clean sample runs):
  Jev pre-audit (task well-formed?) → Laya direct-SDK verdict on the
  factor state → Jev post-audit (3 pinned rules) → envelope logged to
  versus.jsonl with the engine signal alongside.

Rules: Laya confidence is labeled UNCALIBRATED until our own n>=20
remap says otherwise (its checkpoint warns this itself). Post-audit
flags, never blocks. Gateway untouched; this is our-side harness.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
import uuid

AUDIT_RULES = ("(1) direction + confidence fields present, "
               "(2) confidence within 0..1, "
               "(3) evidence factors present")


def _jev_classify(text: str, timeout_s: float = 120.0) -> dict:
    from mcp import Client, StdioServerParameters
    params = StdioServerParameters(command=sys.executable,
                                   args=["-m", "jev_mcp_bridge"])

    async def _go():
        async with Client(params, read_timeout_seconds=30) as client:
            res = await client.call_tool(
                "classify",
                arguments={"task_description": text,
                           "request_id": str(uuid.uuid4()),
                           "protocol_version": "1.0"},
                read_timeout_seconds=30)
            for c in getattr(res, "content", []) or []:
                t = getattr(c, "text", None)
                if t:
                    try:
                        return json.loads(t)
                    except ValueError:
                        return {"text": t[:300]}
        return {}

    return asyncio.run(asyncio.wait_for(_go(), timeout=timeout_s))


def _laya_predict(symbol: str, factors: dict) -> dict:
    import laya
    router = laya.Router()
    t = time.time()
    out = router.predict(
        {"symbol": symbol, "factors": factors},
        {"direction": {
            "type": "choice",
            "instructions": (f"Most likely 3-month direction for {symbol} "
                             "from these factor scores."),
            "criteria": ["bullish", "bearish", "neutral"]}})
    try:
        ans = out["answers"]["direction"]
        return {"decision": ans.get("choice"),
                "confidence": ans.get("confidence"),
                "probabilities": ans.get("probabilities", {}),
                "confidence_note": "UNCALIBRATED (checkpoint warning) "
                                   "until n>=20 remap",
                "predict_s": round(time.time() - t, 1)}
    except (KeyError, TypeError):
        return {"error": str(out)[:200]}


def run_decision(symbol: str, factors: dict, engine_signal: dict,
                 jev_fn=None, laya_fn=None) -> dict:
    """Run the full pipeline. fns injectable (tests pass fakes)."""
    jev_fn = jev_fn or _jev_classify
    laya_fn = laya_fn or _laya_predict
    t = time.time()
    try:
        pre = jev_fn(f"Market analysis task: 3-month direction verdict "
                     f"for {symbol} from factor scores. Confirm well-formed "
                     f"and governed.")
        pre_ms = round((time.time() - t) * 1000)
    except Exception as e:
        pre, pre_ms = {"error": f"{type(e).__name__}: {e}"[:150]}, 0
    try:
        laya = laya_fn(symbol, factors)
    except Exception as e:
        laya = {"error": f"{type(e).__name__}: {e}"[:150]}
    try:
        post = jev_fn(f"Audit this decision against {AUDIT_RULES}. "
                      f"JSON: {json.dumps(laya)[:400]}")
    except Exception as e:
        post = {"error": f"{type(e).__name__}: {e}"[:150]}
    return {"symbol": symbol, "engine": engine_signal, "laya": laya,
            "jev_pre": pre, "jev_post": post,
            "rules": AUDIT_RULES, "pre_ms": pre_ms,
            "wall_s": round(time.time() - t, 1)}


def log_decision(envelope: dict, path=None) -> dict:
    """Append envelope to the versus log as a governed bout."""
    from finance_mcp import versus
    bout = {"id": "G" + uuid.uuid4().hex[:8], "ts": time.time(),
            "symbol": envelope["symbol"],
            "ours": engine_signal_to_score(envelope.get("engine", {})),
            "factors": [], "laya": envelope.get("laya"),
            "jev": {"pre": envelope.get("jev_pre"),
                    "post": envelope.get("jev_post")},
            "governed": True, "ours_hit": None, "laya_hit": None}
    p = versus._log_path(path)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(bout, ensure_ascii=True) + "\n")
    return bout


def engine_signal_to_score(engine: dict) -> float:
    try:
        return round(float(engine.get("composite", 0.0)), 3)
    except (ValueError, TypeError):
        return 0.0
