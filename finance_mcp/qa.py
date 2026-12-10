"""Ask box — deterministic Q&A over live system state.

No LLM server-side (arch scope: session LLM only). A keyword router
answers from the real engines; anything outside its intents gets an
honest menu of what it CAN answer, never a hallucinated reply.
"""

from __future__ import annotations

from typing import Callable


def answer(q: str, hooks: dict[str, Callable]) -> dict:
    """Route *q* to a live answer. hooks: scorecard, ledger, watchlist,
    universe, quote(symbol), news(symbol), picks()."""
    t = q.lower().strip()
    sym = _symbol(t, hooks)
    if any(k in t for k in ("hit rate", "hitrate", "accuracy", "score",
                            "how am i doing", "performance")):
        s = hooks["scorecard"]()
        return {"answer": f"Hit-rate {s['hit_rate']}% "
                          f"({s['counts']['hits']} hits, "
                          f"{s['counts']['misses']} misses, "
                          f"{s['counts']['resolved']} resolved). "
                          f"Brier {s['brier']}.",
                "intent": "scorecard"}
    if any(k in t for k in ("best", "top", "invest", "buy what", "pick")):
        p = hooks["picks"]()
        names = ", ".join(
            f"{x['symbol']} ({x['composite']:+.2f})" for x in p[:3])
        return {"answer": f"Top right now: {names or 'run a sweep first'}. "
                          "Full plans on /picks — files nothing until you adopt.",
                "intent": "picks"}
    if "watchlist" in t:
        w = hooks["watchlist"]()
        names = ", ".join(
            f"#{e['rank']} {e['instrument']}" for e in w[:5])
        return {"answer": f"Watchlist: {names or 'empty'}.",
                "intent": "watchlist"}
    if "alert" in t:
        a = hooks["alerts"]()
        return {"answer": f"{a.get('pending', 0)} engine alerts pending; "
                          f"rules live on /alerts.", "intent": "alerts"}
    if sym and any(k in t for k in ("price", "quote", "nav", "rate",
                                    "worth", "move", "why", "news")):
        n = hooks["news"](sym)
        first = n[0]["title"][:80] if n else "no headlines"
        return {"answer": f"{sym}: {hooks['quote'](sym)}. Top story: {first}.",
                "intent": "instrument"}
    if any(k in t for k in ("thesis", "theses", "ledger", "calls",
                            "pending", "resolved")):
        l = hooks["ledger"]()
        return {"answer": f"Ledger: {l['total']} theses, "
                          f"{l['pending']} pending, {l['resolved']} resolved.",
                "intent": "ledger"}
    return {"answer": ("I answer from live state: scorecard, best picks, "
                       "watchlist, alerts, any symbol's price/news, ledger. "
                       "Try 'what is my hit rate' or 'best stocks now'."),
            "intent": "help"}


def _symbol(t: str, hooks: dict[str, Callable]) -> str:
    for s in hooks.get("symbols", lambda: [])():
        if s.lower() in t or s.split(".")[0].lower() in t:
            return s
    return ""
