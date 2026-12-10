"""Tests for governed pipeline (fakes, no models, no MCP)."""

from __future__ import annotations

from finance_mcp import governed


def _jev_ok(text):
    return {"status": "SUCCESS", "result": {"classification": {"risk": "LOW"}}}


def _laya_ok(symbol, factors):
    return {"decision": "bullish", "confidence": 0.6,
            "predict_s": 1.9,
            "confidence_note": "UNCALIBRATED"}


class TestRunDecision:
    def test_envelope(self):
        env = governed.run_decision("X.NS", {"momentum": 0.5},
                                    {"composite": 0.3},
                                    jev_fn=_jev_ok, laya_fn=_laya_ok)
        assert env["symbol"] == "X.NS"
        assert env["laya"]["decision"] == "bullish"
        assert "UNCALIBRATED" in env["laya"]["confidence_note"]
        assert env["jev_pre"]["status"] == "SUCCESS"
        assert "wall_s" in env

    def test_laya_failure_kept(self):
        def boom(symbol, factors):
            raise RuntimeError("model down")
        env = governed.run_decision("X.NS", {}, {"composite": 0.1},
                                    jev_fn=_jev_ok, laya_fn=boom)
        assert "error" in env["laya"]
        assert env["engine"]["composite"] == 0.1

    def test_jev_failure_kept(self):
        def boom(text):
            raise TimeoutError("nope")
        env = governed.run_decision("X.NS", {}, {"composite": 0.1},
                                    jev_fn=boom, laya_fn=_laya_ok)
        assert "error" in env["jev_pre"]
        assert env["laya"]["decision"] == "bullish"


class TestLogDecision:
    def test_logged_as_bout(self, tmp_path):
        from finance_mcp import versus
        env = governed.run_decision("X.NS", {}, {"composite": 0.2},
                                    jev_fn=_jev_ok, laya_fn=_laya_ok)
        b = governed.log_decision(env, path=tmp_path / "v.jsonl")
        assert b["id"].startswith("G") and b["governed"] is True
        assert versus.list_bouts(tmp_path / "v.jsonl")[0]["id"] == b["id"]

    def test_score_counts_governed(self, tmp_path):
        from finance_mcp import versus
        p = tmp_path / "v.jsonl"
        env = governed.run_decision("X.NS", {}, {"composite": 0.2},
                                    jev_fn=_jev_ok, laya_fn=_laya_ok)
        b = governed.log_decision(env, path=p)
        versus.resolve_bout(b["id"], ours_hit=True, laya_hit=True,
                            path=p)
        s = versus.score(p)
        assert s["ours"]["hit_rate"] == 100.0
