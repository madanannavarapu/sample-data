"""Tests for system picks (pure math, no network)."""

from __future__ import annotations

import pytest

from finance_mcp.picks import confidence_for, propose_plan, workup


_SNAP = {"returns_3m": 12.0, "above_200dma": True, "regime": "bull",
         "days_to_catalyst": 10, "pe": 22.0, "roe": 20.0,
         "sector_rs": 0.5, "volume_z": 1.0, "news_tone": 0.3,
         "analyst_revisions": 2, "fiis": 3000, "volatility": 15.0,
         "insider_buying": True, "delivery_pct": 60.0,
         "mf_consistency": 0.7, "event_risk_pass": True, "_n": 1}


class TestConfidence:
    def test_bands(self):
        assert confidence_for(0.5) == "high"
        assert confidence_for(0.3) == "moderate"
        assert confidence_for(0.1) == "low"


class TestPlan:
    def test_fixed_rules(self):
        p = propose_plan("X", 100.0, 0.5)
        assert (p["buy_low"], p["buy_high"]) == (97.0, 100.0)
        assert (p["target_low"], p["target_high"]) == (115.0, 125.0)
        assert p["invalidation"] == 92.0
        assert p["confidence_bucket"] == "high"
        assert p["risk_reward"] > 0 and p["position_size"] > 0

    def test_low_confidence(self):
        assert propose_plan("X", 100.0, 0.0)["confidence_bucket"] == "low"

    def test_duration_fields(self):
        p = propose_plan("X", 100.0, 0.5)
        assert p["hold_duration"] == "6M" and len(p["review_by"]) == 10

    def test_review_by(self):
        from finance_mcp.picks import review_by
        assert review_by("6M", "2025-01-01") == "2025-06-30"


class TestFundPick:
    def test_workup(self):
        from finance_mcp.picks import fund_workup
        bars = [{"date": f"2025-01-{i:02d}", "close": 10.0 + i * 0.1}
                for i in range(1, 32)]
        w = fund_workup(119051, bars)
        assert w["confidence"] in ("low", "moderate", "high")
        assert w["ret_pct"] > 0

    def test_thin_history_rejected(self):
        from finance_mcp.picks import fund_workup
        with pytest.raises(ValueError):
            fund_workup(1, [{"date": "2025-01-01", "close": 1.0}])

    def test_fund_plan(self):
        from finance_mcp.picks import propose_fund_plan
        p = propose_fund_plan(119051, 10.0, 0.5)
        assert (p["buy_low"], p["buy_high"]) == (9.9, 10.0)
        assert p["hold_duration"] == "1Y"


class TestWorkup:
    def test_sixteen_factors(self):
        w = workup("X", _SNAP)
        assert len(w["factors"]) == 16
        assert -1.0 <= w["composite"] <= 1.0
        assert w["confidence"] in ("low", "moderate", "high")

    def test_bullish_beats_bearish(self):
        bad = dict(_SNAP, returns_3m=-15.0, above_200dma=False,
                   regime="bear", event_risk_pass=False)
        assert workup("A", _SNAP)["composite"] > workup("B", bad)["composite"]


class TestLiveInputs:
    def test_cross_sectional_factors(self, monkeypatch):
        from finance_mcp import picks
        monkeypatch.setattr(picks, "_regime", lambda: "neutral")
        monkeypatch.setattr(picks, "_news_tone", lambda s: 0.4)
        monkeypatch.setattr(picks, "_days_to_catalyst", lambda s: 12)
        board = [
            {"symbol": "A.NS", "ret_3m_pct": 20.0, "above_200dma": True,
             "pct_above_200dma": 10.0, "price": 100.0, "sector": "Tech"},
            {"symbol": "B.NS", "ret_3m_pct": 5.0, "above_200dma": True,
             "pct_above_200dma": 1.0, "price": 50.0, "sector": "Energy"},
        ]
        out = picks.quick_picks(board, {"A.NS": 100.0, "B.NS": 50.0},
                                live=True)
        a, b = out[0]["raw"], out[1]["raw"]
        assert a["momentum_pctile"] > b["momentum_pctile"]
        assert a["trend_score"] > b["trend_score"]
        assert a["news_tone"] == 0.4 and a["days_to_catalyst"] == 12
        assert a["sector_rs"] != b["sector_rs"]
