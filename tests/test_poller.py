"""Tests for finance_mcp universe poller."""

from __future__ import annotations

import pytest

from finance_mcp.poller import Poller, load_universe


def _ok_quote(sym):
    return 100.0, "test", True


def _ok_nav(code):
    return 10.0, "test", True


class TestLoadUniverse:
    def test_missing_file_returns_default(self, tmp_path):
        uni = load_universe(tmp_path / "nope.json")
        assert uni["stocks"] == [] and uni["poll_interval_s"] == 900

    def test_repo_universe_has_entries(self):
        uni = load_universe()
        assert "HDFCBANK.NS" in uni["stocks"]
        assert len(uni["schemes"]) >= 1


class TestPollOnce:
    def test_counts_ok(self):
        p = Poller(_ok_quote, _ok_nav)
        rep = p.poll_once({"stocks": ["A.NS", "B.NS"], "schemes": [1]})
        assert rep.stocks_ok == 2 and rep.schemes_ok == 1
        assert rep.stocks_err == 0 and rep.errors == []
        assert p.polls == 1 and p.last is rep

    def test_counts_errors(self):
        def bad(sym):
            raise ConnectionError("down")
        p = Poller(bad, _ok_nav)
        rep = p.poll_once({"stocks": ["A.NS"], "schemes": []})
        assert rep.stocks_ok == 0 and rep.stocks_err == 1
        assert len(rep.errors) == 1
    def test_alerts_rechecked_for_watched(self):
        calls = [type("C", (), {"instrument": "HDFCBANK"})(),
                 type("C", (), {"instrument": "OTHER"})()]
        fired = []
        p = Poller(_ok_quote, _ok_nav,
                   ranked_fn=lambda: calls,
                   alert_fn=lambda c: fired.append(c.instrument) or [1])
        rep = p.poll_once({"stocks": ["HDFCBANK.NS"], "schemes": []})
        assert rep.alerts_fired == 1
        assert fired == ["HDFCBANK"]

    def test_last_navs(self):
        p = Poller(_ok_quote, _ok_nav)
        p.poll_once({"stocks": [], "schemes": [119051]})
        assert p.last_navs == {"NAV:119051": 10.0}

    def test_start_stop(self):
        p = Poller(_ok_quote, _ok_nav, interval_s=60)
        p.start()
        assert p._thread.is_alive()
        p.stop()
        p._thread.join(timeout=5)
        assert not p._thread.is_alive()


class TestUniverseEdit:
    def test_add_stock(self):
        from finance_mcp.poller import add_symbol
        uni = {"stocks": [], "schemes": []}
        assert add_symbol(uni, "stock", "tcs.ns") is True
        assert uni["stocks"] == ["TCS.NS"]
        assert add_symbol(uni, "stock", "TCS.NS") is False

    def test_add_scheme(self):
        from finance_mcp.poller import add_symbol
        uni = {"stocks": [], "schemes": []}
        assert add_symbol(uni, "scheme", "119051") is True
        assert uni["schemes"] == [119051]
        assert add_symbol(uni, "scheme", "abc") is False

    def test_remove(self):
        from finance_mcp.poller import remove_symbol
        uni = {"stocks": ["TCS.NS"], "schemes": [119051]}
        assert remove_symbol(uni, "stock", "tcs.ns") is True
        assert remove_symbol(uni, "scheme", "119051") is True
        assert remove_symbol(uni, "stock", "NOPE.NS") is False
        assert uni == {"stocks": [], "schemes": []}

    def test_save_load_roundtrip(self, tmp_path):
        from finance_mcp.poller import save_universe, load_universe
        p = tmp_path / "w.json"
        save_universe({"stocks": ["A.NS"], "schemes": [1],
                       "poll_interval_s": 60}, p)
        assert load_universe(p)["stocks"] == ["A.NS"]


class TestSweepOnceADay:
    def test_runs_once_per_day(self):
        calls = []
        p = Poller(_ok_quote, _ok_nav,
                   sweep_fn=lambda: calls.append(1) or 1)
        uni = {"stocks": [], "schemes": []}
        p.poll_once(uni)
        p.poll_once(uni)
        p.poll_once(uni)
        assert len(calls) == 1

    def test_sweep_error_does_not_stick(self):
        calls = []

        def flaky():
            calls.append(1)
            if len(calls) == 1:
                raise ConnectionError("down")
            return 1

        p = Poller(_ok_quote, _ok_nav, sweep_fn=flaky)
        uni = {"stocks": [], "schemes": []}
        rep = p.poll_once(uni)
        assert any("sweep" in e for e in rep.errors)
        assert p.sweep_day == ""
        p.poll_once(uni)
        assert len(calls) == 2 and p.sweep_day != ""

    def test_no_sweep_fn_is_fine(self):
        p = Poller(_ok_quote, _ok_nav)
        rep = p.poll_once({"stocks": [], "schemes": []})
        assert rep.errors == []
