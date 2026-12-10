"""Integration tests for finance_mcp MCP server — M10.

Verifies that all MCP tools (cache, data, ledger, thesis, scoring,
factors, ranking, alerts, backtest) are properly registered and
callable through the server module. Async MCP tools are awaited
via asyncio.run().
"""

from __future__ import annotations

import asyncio

import pytest

from finance_mcp.server import (
    _cache, _ledger, _scorer, _factor_engine,
    _ranking, _alerts, _backtest,
    cache_status, cache_put, cache_invalidate,
    health,
    quote, nav,
    ledger_view,
    score_thesis, factor_scores, scorecard,
    rank_call, watchlist, alert_check, alert_summary,
    backtest_run,
)


def _run(coro):
    """Run an async coroutine to completion."""
    return asyncio.run(coro)


class TestServerWiring:
    """Verify all server-level components are initialized."""

    def test_cache_component(self):
        assert _cache is not None

    def test_ledger_component(self):
        assert _ledger is not None

    def test_scorer_component(self):
        assert _scorer is not None

    def test_factor_engine_component(self):
        assert _factor_engine is not None

    def test_ranking_component(self):
        assert _ranking is not None

    def test_alerts_component(self):
        assert _alerts is not None

    def test_backtest_component(self):
        assert _backtest is not None


class TestCacheTools:
    def test_cache_status(self):
        result = _cache.health_report()
        assert isinstance(result, dict)

    def test_cache_put(self):
        result = _run(cache_put(source="quotes", symbol="HDFCBANK", value="719.05"))
        assert result.get("ok") is True

    def test_cache_invalidate(self):
        _run(cache_put(source="quotes", symbol="HDFCBANK", value="719.05"))
        result = _run(cache_invalidate(source="quotes", symbol="HDFCBANK"))
        assert result.get("ok") is True

    def test_cache_health_report(self):
        from finance_mcp.cache import TTLCache
        c = TTLCache()
        c.put("quotes", "HDFCBANK", "719.05")
        report = c.health_report()
        assert isinstance(report, dict)
        assert "quotes" in report


class TestDataTools:
    def test_quote_returns_dict(self):
        result = _run(quote(symbol="HDFCBANK"))
        assert isinstance(result, dict)
        assert "symbol" in result

    def test_nav_returns_dict(self):
        result = _run(nav(scheme_code=119051))
        assert isinstance(result, dict)
        assert "scheme_code" in result or "error" in result


class TestLedgerTools:
    def test_ledger_view(self):
        result = _run(ledger_view())
        assert isinstance(result, dict)
        assert "total" in result


class TestScoringTools:
    def test_scorecard(self):
        result = _run(scorecard())
        assert isinstance(result, dict)
        assert "hit_rate" in result

    def test_score_thesis(self):
        from finance_mcp.scoring import ScoredCall
        _scorer.record(ScoredCall(
            thesis_id="T1", confidence_raw=65,
            confidence_bucket="moderate", hit=True))
        result = _run(score_thesis(thesis_id="T1", hit=True))
        assert result.get("ok") is True
        assert result.get("thesis_id") == "T1"


class TestFactorTools:
    def test_factor_scores(self):
        result = _run(factor_scores(instrument="HDFCBANK"))
        assert isinstance(result, dict)
        assert "instrument" in result
        assert "factors" in result
        assert len(result["factors"]) == 16


class TestRankingTools:
    def test_rank_call(self):
        result = _run(rank_call(
            thesis_id="T1", instrument="HDFCBANK",
            factor_names=["momentum", "trend"],
            factor_scores=[0.5, 0.3]))
        assert result.get("ok") is True
        assert "composite_score" in result

    def test_watchlist(self):
        result = _run(watchlist(top_n=5))
        assert isinstance(result, dict)
        assert "entries" in result

    def test_alert_check(self):
        result = _run(alert_check(thesis_id="T1"))
        assert isinstance(result, dict)

    def test_alert_summary(self):
        result = _run(alert_summary())
        assert isinstance(result, dict)


class TestVerdict:
    def test_no_price(self):
        from market_monitor_app import _verdict
        assert "no live price" in _verdict(700, 750, 680, None)

    def test_broken(self):
        from market_monitor_app import _verdict
        assert "broken" in _verdict(700, 750, 680, 670.0)

    def test_actionable(self):
        from market_monitor_app import _verdict
        assert "actionable" in _verdict(700, 750, 680, 719.05)

    def test_wait(self):
        from market_monitor_app import _verdict
        assert "wait" in _verdict(700, 750, 680, 690.0)

    def test_chasing(self):
        from market_monitor_app import _verdict
        assert "chasing" in _verdict(700, 750, 680, 800.0)


class TestToppers:
    def test_empty_sweep(self, monkeypatch, tmp_path):
        import market_monitor_app as app
        from finance_mcp import history
        monkeypatch.setattr("finance_mcp.screener.load_sweep",
                            lambda: {"as_of": None, "board": []})
        monkeypatch.setattr("finance_mcp.screener.mf_search",
                            lambda q, limit=20: [])
        monkeypatch.setattr(history, "HISTORY_CSV",
                            str(tmp_path / "h.csv"))
        brief = app._top_brief()
        assert brief == {"stocks": [], "funds": []}


class TestBacktestTool:
    def test_backtest_run(self):
        signals = [{
            "timestamp": "2025-01-01",
            "instrument": "HDFCBANK",
            "factor_snapshot": {
                "returns_3m": 5.0, "above_200dma": True,
                "regime": "bull", "days_to_catalyst": 15,
                "pe": 25.0, "roe": 18.0, "sector_rs": 0.8,
                "volume_z": 1.5, "news_tone": 0.4,
                "analyst_revisions": 3, "fiis": 2000,
                "volatility": 18.0, "insider_buying": True,
                "delivery_pct": 58.0, "mf_consistency": 0.7,
                "event_risk_pass": True, "_n": 1},
            "actual_hit": True,
            "magnitude_error": 1.0,
        }]
        result = _run(backtest_run(signals=signals))
        assert isinstance(result, dict)
        assert "total" in result
        assert "hit_rate" in result
        assert "brier" in result
        assert "per_factor_ablation" in result
