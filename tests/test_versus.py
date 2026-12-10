"""Tests for versus shootout (fake gateway client, no models)."""

from __future__ import annotations

from finance_mcp import versus


class _FakeClient:
    async def connect(self):
        pass

    async def close(self):
        pass

    def _laya(self):
        return self

    async def call_tool(self, name, arguments=None,
                        read_timeout_seconds=None):
        assert name == "laya_predict"
        assert "factors" in arguments["state"]
        return _Res()

    async def jev_classify(self, task_description, correlation_id):
        return {"label": "analysis", "task": task_description[:10]}


class _Res:
    content = [type("C", (), {"text": '{"direction": "bullish"}'})()]


class TestVersus:
    def test_bout_logged(self, tmp_path):
        p = tmp_path / "v.jsonl"
        b = versus.run_bout("X.NS", [{"name": "momentum", "score": 0.5}],
                            0.3, client=_FakeClient(), path=p)
        assert b["laya"] == {"direction": "bullish"}
        assert b["jev"]["label"] == "analysis"
        assert len(versus.list_bouts(p)) == 1

    def test_resolve_and_score(self, tmp_path):
        p = tmp_path / "v.jsonl"
        b = versus.run_bout("X.NS", [], 0.3, client=_FakeClient(), path=p)
        assert versus.resolve_bout("NOPE", True, path=p) is False
        assert versus.resolve_bout(b["id"], ours_hit=True,
                                   laya_hit=False, path=p) is True
        s = versus.score(p)
        assert (s["ours"]["hit_rate"], s["laya"]["hit_rate"]) == (100.0, 0.0)

    def test_empty_score(self, tmp_path):
        s = versus.score(tmp_path / "no.jsonl")
        assert s == {"bouts": 0, "ours": {"n": 0, "hit_rate": 0.0},
                     "laya": {"n": 0, "hit_rate": 0.0}}
