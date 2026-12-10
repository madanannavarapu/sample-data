"""finance_mcp MCP server entry point.

Uses the official Python MCP SDK (mcp>=2,<3) with stdio transport.
M1: cache.  M2: quote/NAV.  M3: thesis capture + ledger.

See MARKET_MONITOR_ARCHITECTURE.md for the full design.
"""

from __future__ import annotations

from mcp.server import MCPServer
from mcp.server.mcpserver.context import Context

from dataclasses import asdict

from finance_mcp.cache import TTLCache
from finance_mcp.amfi import fetch_nav
from finance_mcp.quotes import fetch_quote
from finance_mcp.news import fetch_news
from finance_mcp import history as hist
from finance_mcp import surveillance as surveil
from finance_mcp.ledger import Ledger, Thesis
from finance_mcp.thesis import capture_thesis
from finance_mcp.scoring import Scorer, ScoredCall
from finance_mcp.factors import FactorEngine
from finance_mcp.ranking import RankingEngine
from finance_mcp.alerts import AlertEngine
from finance_mcp.backtest import BacktestEngine, BacktestSignal

_cache = TTLCache()
_ledger = Ledger()
_scorer = Scorer()
_factor_engine = FactorEngine()
_ranking = RankingEngine()
_alerts = AlertEngine()
_backtest = BacktestEngine()


def seed_scorer_from_ledger(ledger: Ledger, scorer: Scorer) -> int:
    """Rebuild in-memory scorer from the persisted ledger.

    The scorer used to reset to 0% on every restart, which made the
    dashboard disagree with the predictions list. Ledger is the single
    source of truth; this rehydrates the derived metrics from it.
    """
    n = 0
    for r in ledger.all():
        hit = (None if r.outcome is None
               else r.outcome in ("HIT", "HIT(early)"))
        scorer.record(ScoredCall(
            thesis_id=r.thesis_id,
            confidence_raw=float(r.confidence_raw),
            confidence_bucket=r.confidence_bucket,
            hit=hit))
        n += 1
    return n


seed_scorer_from_ledger(_ledger, _scorer)

mcp = MCPServer("finance-monitor", lifespan=None)


@mcp.tool()
async def health(ctx: Context) -> dict:
    """Health of the finance_mcp cache and data sources."""
    return {"status": "ok", "cache_entries": len(_cache), **_cache.health_report()}


@mcp.tool()
async def cache_status(ctx: Context) -> dict:
    """Freshness of every cached data source."""
    return _cache.health_report()


@mcp.tool()
async def cache_put(source: str, symbol: str, value: str) -> dict:
    if source not in ("quotes", "nav", "news", "calendar"):
        return {"error": f"unknown source '{source}'"}
    _cache.put(source, symbol, value)
    return {"ok": True, "source": source, "symbol": symbol, "fresh": True}


@mcp.tool()
async def cache_invalidate(source: str, symbol: str) -> dict:
    _cache.invalidate(source, symbol)
    return {"ok": True, "source": source, "symbol": symbol}


@mcp.tool()
async def quote(symbol: str) -> dict:
    try:
        value, source, fresh = fetch_quote(symbol, cache=_cache)
        return {"symbol": symbol, "value": value, "source": source, "fresh": fresh}
    except ConnectionError as e:
        return {"symbol": symbol, "error": str(e)}


@mcp.tool()
async def nav(scheme_code: int) -> dict:
    try:
        value, source, fresh = fetch_nav(scheme_code, cache=_cache)
        return {"scheme_code": scheme_code, "nav": value, "source": source, "fresh": fresh}
    except (ConnectionError, ValueError) as e:
        return {"scheme_code": scheme_code, "error": str(e)}


@mcp.tool()
async def surveillance_check(symbol: str) -> dict:
    """ASM/GSM flag check for a symbol, with per-list sources."""
    lists = surveil.live_lists()
    return {"symbol": symbol, "flag": surveil.is_flagged(symbol, lists),
            "sources": lists["sources"], "live_ok": lists["ok"]}


@mcp.tool()
async def file_thesis(
    instrument: str,
    direction: str,
    buy_low: float,
    buy_high: float,
    target_low: float,
    target_high: float,
    hold_duration: str,
    invalidation: float,
    confidence_bucket: str,
    drivers: str = "",
    evidence: str = "",
    event_note: str = "",
    current_price: float | None = None,
    override: bool = False,
) -> dict:
    """Capture a new thesis with the full trade plan."""
    flag = surveil.is_flagged(instrument)
    if flag and not override:
        return {"error": f"{flag}-flagged: thesis refused "
                         f"(override=True to proceed)"}
    try:
        t = capture_thesis(
            instrument=instrument, direction=direction,
            buy_low=buy_low, buy_high=buy_high,
            target_low=target_low, target_high=target_high,
            hold_duration=hold_duration, invalidation=invalidation,
            confidence_bucket=confidence_bucket, drivers=drivers,
            evidence=evidence, event_note=event_note,
            current_price=current_price,
        )
        tid = _ledger.append(t)
        return {"ok": True, "thesis_id": tid, "instrument": instrument,
                "expected_down_pct": t.expected_down_pct,
                "risk_reward": t.risk_reward, "position_size": t.position_size}
    except (ValueError, KeyError) as e:
        return {"error": str(e)}


@mcp.tool()
async def ledger_view() -> dict:
    """All theses with outcomes."""
    rows = _ledger.all()
    return {"total": len(rows), "pending": len(_ledger.pending()),
            "resolved": len(_ledger.resolved()),
            "rows": [asdict(r) for r in rows]}


@mcp.tool()
async def resolve_thesis(thesis_id: str, outcome: str,
                         actual_return: float | None = None,
                         resolution_date: str | None = None) -> dict:
    """Mark a thesis resolved (outcome: HIT(early)|STOPPED|horizon)."""
    try:
        row = _ledger.resolve(thesis_id, outcome, actual_return, resolution_date)
        return {"ok": True, "thesis_id": thesis_id, "outcome": row.outcome,
                "actual_return": row.actual_return,
                "resolution_date": row.resolution_date}
    except (ValueError, KeyError) as e:
        return {"error": str(e)}


@mcp.tool()
async def score_thesis(thesis_id: str, hit: bool,
                        magnitude_error: float | None = None) -> dict:
    """Record a resolution in the scoring engine (hit-rate, Brier, magnitude)."""
    try:
        _scorer.add_resolution(thesis_id, hit, magnitude_error)
        call = _scorer.calibrate()[-1] if _scorer._calls else None
        return {"ok": True, "thesis_id": thesis_id, "hit": hit,
                "hit_rate": _scorer.hit_rate(),
                "brier": _scorer.brier_score()}
    except KeyError as e:
        return {"error": str(e)}


@mcp.tool()
async def factor_scores(instrument: str = "HDFCBANK") -> dict:
    """Compute all 16 active factor scores for an instrument snapshot."""
    snapshot = {
        "returns_3m": 5.0, "above_200dma": True, "regime": "bull",
        "days_to_catalyst": 15, "pe": 25.0, "roe": 18.0,
        "sector_rs": 0.8, "volume_z": 1.5, "news_tone": 0.4,
        "analyst_revisions": 3, "fiis": 2000, "volatility": 18.0,
        "insider_buying": True, "delivery_pct": 58.0,
        "mf_consistency": 0.7, "event_risk_pass": True, "_n": 1,
    }
    results = _factor_engine.compute(snapshot)
    return {"instrument": instrument,
            "factors": [{ "name": r.name, "score": r.score,
                          "n": r.n } for r in results]}


@mcp.tool()
async def scorecard() -> dict:
    """Scoring summary: hit-rate, Brier, magnitude RMSE, counts."""
    return {"hit_rate": round(_scorer.hit_rate(), 1),
            "brier": round(_scorer.brier_score(), 4),
            "magnitude_rmse": round(_scorer.magnitude_rmse(), 4),
            "counts": _scorer.count(),
            "calibrated_calls": [c.thesis_id for c in _scorer.calibrate()
                                  if c.confidence_calibrated is not None]}


@mcp.tool()
async def rank_call(thesis_id: str, instrument: str,
                      factor_names: list[str],
                      factor_scores: list[float],
                      confidence_bucket: str = "low") -> dict:
    """Rank a thesis by blending factor scores into a composite."""
    from finance_mcp.factors import FactorResult
    results = [FactorResult(name=n, score=s, n=1)
               for n, s in zip(factor_names, factor_scores)]
    call = _ranking.rank(thesis_id, instrument, results, confidence_bucket)
    return {"ok": True, "thesis_id": thesis_id, "instrument": instrument,
            "composite_score": round(call.composite_score, 4),
            "alert_level": call.alert_level}


@mcp.tool()
async def watchlist(top_n: int = 10) -> dict:
    """Top-N ranked theses by composite score."""
    ranked = _ranking.watchlist(top_n)
    return {"count": len(ranked),
            "entries": [{ "rank": c.rank, "thesis_id": c.thesis_id,
                          "instrument": c.instrument,
                          "composite_score": round(c.composite_score, 4),
                          "alert_level": c.alert_level } for c in ranked]}


@mcp.tool()
async def alert_check(thesis_id: str) -> dict:
    """Check if a ranked call fires an alert (with cooldown)."""
    ranked = [c for c in _ranking.all_ranked() if c.thesis_id == thesis_id]
    if not ranked:
        return {"error": f"thesis {thesis_id} not ranked yet"}
    new_alerts = _alerts.check(ranked[0])
    return {"ok": True, "thesis_id": thesis_id,
            "new_alerts": len(new_alerts),
            "pending": _alerts.alert_summary()}


@mcp.tool()
async def alert_summary() -> dict:
    """Alert engine summary: counts by severity."""
    return _alerts.alert_summary()


@mcp.tool()
async def news(query: str, limit: int = 10) -> dict:
    """Latest news headlines for an instrument (Google News RSS)."""
    try:
        items = fetch_news(query, cache=_cache)
        return {"query": query, "count": len(items),
                "empty": len(items) == 0,
                "items": [{"title": i.title, "link": i.link,
                           "pub_date": i.pub_date, "source": i.source}
                          for i in items[:limit]]}
    except ConnectionError as e:
        return {"query": query, "error": str(e)}


@mcp.tool()
async def delivery(symbol: str) -> dict:
    """Live delivery% for an NSE symbol (bhavcopy, latest trading day)."""
    try:
        from finance_mcp.delivery import fetch_delivery
        pct, day = fetch_delivery(symbol, cache=_cache)
        return {"symbol": symbol, "delivery_pct": pct,
                "trading_date": day}
    except ConnectionError as e:
        return {"symbol": symbol, "error": str(e)}


@mcp.tool()
async def smart_money(symbol: str) -> dict:
    """Bulk/block deal presence for a symbol (7-day lookback)."""
    try:
        from finance_mcp.smartmoney import fetch_smart_money
        seen, day = fetch_smart_money(symbol, cache=_cache)
        return {"symbol": symbol, "deal_seen": seen,
                "evidence_date": day}
    except ConnectionError as e:
        return {"symbol": symbol, "error": str(e)}


@mcp.tool()
async def user_alerts(action: str = "list", kind: str = "",
                      symbol: str = "", level: str = "",
                      note: str = "", rid: str = "") -> dict:
    """List, arm, or remove user alert rules (price/daymove/event)."""
    from finance_mcp import useralerts as ual
    store = ual.load_rules()
    if action == "add":
        try:
            try:
                lv: object = float(level)
            except (ValueError, TypeError):
                lv = level
            rule = ual.add_rule(store, kind, symbol, lv, note)
            ual.save_store(store)
            return {"ok": True, "rule": rule}
        except ValueError as e:
            return {"error": str(e)}
    if action == "remove":
        ok = ual.remove_rule(store, rid)
        ual.save_store(store)
        return {"ok": ok}
    return {"rules": store["rules"], "fired": store["fired"][-10:]}


@mcp.tool()
async def perf_stats(symbol: str, days: int = 365) -> dict:
    """CAGR, alpha vs NIFTY, max drawdown, best/worst month."""
    from finance_mcp import history as _h
    nb = _h.series("^NSEI", days=days)
    return _h.stats(symbol, days=days, benchmark=nb or None)


@mcp.tool()
async def evidence(symbol: str) -> dict:
    """Why-it-moved brief: move vs NIFTY, headlines, gaps."""
    from finance_mcp.evidence import summarize
    q = symbol.split(".")[0]
    try:
        items = fetch_news(q, cache=_cache)
    except Exception:
        items = []
    return summarize(symbol, lambda s: 0.0,
                     lambda s: hist.series(s, days=2),
                     lambda query: items,
                     lambda: hist.series("^NSEI", days=2))


@mcp.tool()
async def ask(question: str) -> dict:
    """Plain-language Q&A over live state (deterministic, no LLM)."""
    from finance_mcp.qa import answer
    from finance_mcp import screener as _scr
    hooks = {
        "scorecard": lambda: {"hit_rate": round(_scorer.hit_rate(), 1),
                              "brier": round(_scorer.brier_score(), 4),
                              "counts": _scorer.count()},
        "ledger": lambda: {"total": len(_ledger.all()),
                           "pending": len(_ledger.pending()),
                           "resolved": len(_ledger.resolved())},
        "watchlist": lambda: [{"rank": c.rank, "instrument": c.instrument}
                              for c in _ranking.watchlist(10)],
        "alerts": lambda: _alerts.alert_summary(),
        "quote": lambda s: str(fetch_quote(s, cache=_cache)[0]),
        "news": lambda s: fetch_news(s, cache=_cache)[:3],
        "picks": lambda: [{"symbol": r["symbol"],
                           "composite": r["screen_score"]}
                          for r in _scr.load_sweep()["board"][:5]],
        "symbols": lambda: [r.instrument for r in _ledger.all()],
    }
    return answer(question, hooks)


@mcp.tool()
async def paper_status() -> dict:
    """Paper book: cash, open positions, closed P&L (mock trading)."""
    from finance_mcp import paper
    book = paper.load_book()
    closed = [p for p in book["positions"] if p["status"] != "open"]
    wins = sum(1 for p in closed if p.get("outcome") == "WIN")
    return {"cash": book["cash"], "auto_buy": book.get("auto_buy", True),
            "open": len(book["positions"]) - len(closed),
            "closed": len(closed), "wins": wins,
            "realized": round(sum(p.get("pnl", 0.0) for p in closed), 2),
            "positions": book["positions"][-20:]}


_versus_jobs: dict[str, dict] = {}
_governed_jobs: dict[str, dict] = {}


@mcp.tool()
async def versus_run(symbol: str) -> dict:
    """Start a versus bout (ours vs Laya). Returns job id immediately —
    Laya's cold handshake takes minutes, so poll versus_status."""
    import threading
    import uuid
    from finance_mcp import versus
    jid = "J" + uuid.uuid4().hex[:6]
    _versus_jobs[jid] = {"status": "running", "symbol": symbol}
    snapshot = {
        "returns_3m": 5.0, "above_200dma": True, "regime": "bull",
        "days_to_catalyst": 15, "pe": 25.0, "roe": 18.0,
        "sector_rs": 0.8, "volume_z": 1.5, "news_tone": 0.4,
        "analyst_revisions": 3, "fiis": 2000, "volatility": 18.0,
        "insider_buying": True, "delivery_pct": 58.0,
        "mf_consistency": 0.7, "event_risk_pass": True, "_n": 1,
    }
    from finance_mcp.picks import workup
    w = workup(symbol.split(".")[0], snapshot)
    threading.Thread(
        target=lambda: _versus_jobs.update(
            {jid: {"status": "done",
                   "bout": versus.run_bout(symbol, w["factors"],
                                           w["composite"])}}),
        daemon=True).start()
    return {"ok": True, "job_id": jid, "ours": w["composite"],
            "note": "poll versus_status; handshake ~2min cold"}


@mcp.tool()
async def versus_status(job_id: str) -> dict:
    """Poll a versus bout started by versus_run."""
    return _versus_jobs.get(job_id, {"status": "unknown"})


@mcp.tool()
async def governed_run(symbol: str) -> dict:
    """Start a governed decision (Jev audits + Laya direct). Job id back
    immediately; poll governed_status. Laya confidence is UNCALIBRATED."""
    import threading
    import uuid
    from finance_mcp import governed
    from finance_mcp.picks import workup
    snap = {
        "returns_3m": 5.0, "above_200dma": True, "regime": "bull",
        "days_to_catalyst": 15, "pe": 25.0, "roe": 18.0,
        "sector_rs": 0.8, "volume_z": 1.5, "news_tone": 0.4,
        "analyst_revisions": 3, "fiis": 2000, "volatility": 18.0,
        "insider_buying": True, "delivery_pct": 58.0,
        "mf_consistency": 0.7, "event_risk_pass": True, "_n": 1,
    }
    w = workup(symbol.split(".")[0], snap)
    jid = "G" + uuid.uuid4().hex[:6]
    _governed_jobs[jid] = {"status": "running", "symbol": symbol}

    def _job():
        env = governed.run_decision(
            symbol, {f["name"]: f["score"] for f in w["factors"]},
            {"composite": w["composite"]})
        bout = governed.log_decision(env)
        _governed_jobs[jid] = {"status": "done", "envelope": env,
                               "bout_id": bout["id"]}

    threading.Thread(target=_job, daemon=True).start()
    return {"ok": True, "job_id": jid, "ours": w["composite"]}


@mcp.tool()
async def governed_status(job_id: str) -> dict:
    """Poll a governed decision started by governed_run."""
    return _governed_jobs.get(job_id, {"status": "unknown"})


@mcp.tool()
async def toppers(n_stocks: int = 10, n_mf: int = 5) -> dict:
    """Top stocks + MFs, fully enriched. Files nothing, scores nothing."""
    from finance_mcp import screener as _scr
    from finance_mcp.delivery import fetch_many as _fm
    from finance_mcp.smartmoney import check_many as _cm
    from finance_mcp import surveillance as _sv
    board = _scr.load_sweep()["board"][:n_stocks]
    syms = [r["symbol"] for r in board]
    try:
        dlv = _fm(syms, cache=_cache)
    except Exception:
        dlv = {}
    try:
        sm = _cm(syms, cache=_cache)
    except Exception:
        sm = {}
    lists = _sv.live_lists()
    return {"stocks": [
        {"symbol": r["symbol"], "price": r["price"],
         "ret_3m_pct": r["ret_3m_pct"],
         "delivery_pct": dlv.get(r["symbol"], (None, ""))[0],
         "deal_date": sm.get(r["symbol"], ""),
         "flag": _sv.is_flagged(r["symbol"], lists)} for r in board]}


@mcp.tool()
async def auto_picks(n_stocks: int = 5, n_mf: int = 3) -> dict:
    """System picks: full factor workup + proposed plans. Files nothing."""
    from finance_mcp import screener as _scr
    from finance_mcp.picks import workup, propose_plan
    board = _scr.load_sweep()["board"][:n_stocks]
    out = []
    for r in board:
        snap = {"returns_3m": r["ret_3m_pct"],
                "above_200dma": r["above_200dma"] is True,
                "regime": "neutral", "days_to_catalyst": 999,
                "pe": 25.0, "roe": 15.0, "sector_rs": 0.0,
                "volume_z": 0.0, "news_tone": 0.0,
                "analyst_revisions": 0, "fiis": 0, "volatility": 20.0,
                "insider_buying": False,
                "delivery_pct": 50.0, "mf_consistency": 0.5,
                "event_risk_pass": True, "_n": 1}
        w = workup(r["symbol"].split(".")[0], snap)
        out.append({"symbol": r["symbol"], **w,
                    "plan": propose_plan(r["symbol"].split(".")[0],
                                         float(r["price"]),
                                         w["composite"])})
    out.sort(key=lambda p: p["composite"], reverse=True)
    return {"picks": out}


@mcp.tool()
async def screen(top_n: int = 20) -> dict:
    """NIFTY 500 price screen — top_n by momentum + trend (cached board)."""
    from finance_mcp import screener
    sweep = screener.load_sweep()
    return {"as_of": sweep["as_of"], "count": len(sweep["board"]),
            "top": sweep["board"][:top_n]}


@mcp.tool()
async def mf_search(query: str, limit: int = 20) -> dict:
    """Search all AMFI schemes by name."""
    try:
        from finance_mcp import screener
        return {"query": query,
                "results": screener.mf_search(query, limit)}
    except ConnectionError as e:
        return {"query": query, "error": str(e)}


@mcp.tool()
async def concall(symbol: str) -> dict:
    """Earnings brief: date, quarterly QoQ, related news."""
    from finance_mcp.concall import get_brief
    try:
        items = fetch_news(symbol.split(".")[0], cache=_cache)
    except Exception:
        items = []
    return get_brief(symbol, news_fn=lambda q: items)


@mcp.tool()
async def seasonality(symbol: str) -> dict:
    """Monthly seasonality from stored bars (candidate factor #18)."""
    from finance_mcp import history as _h
    return _h.seasonality(symbol)


@mcp.tool()
async def fo_gauge(symbol: str) -> dict:
    """PCR sentiment gauge, nearest expiry. Sentiment only, never traded."""
    try:
        from finance_mcp.fo import pcr
        return pcr(symbol)
    except Exception as e:
        return {"symbol": symbol, "available": False, "error": str(e)}


@mcp.tool()
async def cues() -> dict:
    """Global cues: S&P 500, Brent, USD/INR, Dollar index (Yahoo)."""
    from finance_mcp.quotes import fetch_quote
    out = []
    for name, sym in {"S&P 500": "^GSPC", "Brent": "BZ=F",
                      "USD/INR": "INR=X",
                      "Dollar idx": "DX-Y.NYB"}.items():
        try:
            v, src, fresh = fetch_quote(sym, cache=_cache)
            out.append({"name": name, "symbol": sym, "value": v,
                        "source": src})
        except Exception as e:
            out.append({"name": name, "symbol": sym, "error": str(e)})
    return {"cues": out}


@mcp.tool()
async def breadth() -> dict:
    """Universe advance/decline from stored bars (candidate factor #17)."""
    from finance_mcp import history as _h
    from finance_mcp.poller import load_universe as _lu
    return _h.breadth(_lu().get("stocks", []))


@mcp.tool()
async def xirr(flows: list[list]) -> dict:
    """XIRR for [[date, amount], ...]. Negative = invest."""
    try:
        from finance_mcp.xirr import xirr as _x
        return {"ok": True,
                "xirr_pct": round(_x([(f[0], float(f[1])) for f in flows])
                                  * 100, 2)}
    except ValueError as e:
        return {"error": str(e)}


@mcp.tool()
async def history(symbol: str, days: int = 90, backfill: bool = False) -> dict:
    """Daily close history for a symbol (flat CSV; polls append, backfill fills)."""
    try:
        if backfill:
            hist.backfill(symbol)
        bars = hist.series(symbol, days)
        return {"symbol": symbol, "bars": bars, "count": len(bars)}
    except Exception as e:
        return {"symbol": symbol, "error": str(e)}


@mcp.tool()
async def backtest_run(signals: list[dict]) -> dict:
    """Replay historical signals through the engine and report hit-rate, Brier, ablation."""
    bs = [BacktestSignal(
        timestamp=s["timestamp"], instrument=s["instrument"],
        factor_snapshot=s["factor_snapshot"], actual_hit=s["actual_hit"],
        magnitude_error=s.get("magnitude_error"))
        for s in signals]
    _backtest.load(bs)
    result = _backtest.run()
    return {"total": result.total, "hit_rate": round(result.hit_rate, 1),
            "brier": round(result.brier_score, 4),
            "magnitude_rmse": round(result.magnitude_rmse, 4),
            "by_instrument": result.by_instrument,
            "per_factor_ablation": result.per_factor_ablation}


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
