"""Tests for paper trading engine (no network)."""

from __future__ import annotations

import pytest

from finance_mcp import paper


def _book():
    return {"cash": 1000000.0, "positions": [], "auto_buy": True}


class TestOpen:
    def test_buy(self):
        b = _book()
        p = paper.open_position(b, "A.NS", 100.0, 10.0, 115.0, 92.0, {})
        assert p["id"] == "P001" and b["cash"] == 999000.0
        import datetime as _dt
        assert p["buy_date"] == _dt.date.today().isoformat()

    def test_dupe(self):
        b = _book()
        paper.open_position(b, "A.NS", 100.0, 10.0, 115.0, 92.0, {})
        with pytest.raises(ValueError):
            paper.open_position(b, "A.NS", 100.0, 10.0, 115.0, 92.0, {})

    def test_broke(self):
        b = _book()
        with pytest.raises(ValueError):
            paper.open_position(b, "A.NS", 100.0, 999999.0, 115.0, 92.0,
                                {})

    def test_save_load(self, tmp_path):
        p = tmp_path / "p.json"
        b = _book()
        paper.open_position(b, "A.NS", 100.0, 10.0, 115.0, 92.0, {})
        paper.save_book(b, p)
        assert paper.load_book(p)["positions"][0]["qty"] == 10.0

    def test_missing_file(self, tmp_path):
        assert paper.load_book(tmp_path / "no.json")["cash"] == 1000000.0

    def test_no_position_cap(self):
        b = _book()
        for i in range(15):
            paper.open_position(b, f"S{i}.NS", 10.0, 1.0, 12.0, 8.0, {})
        assert len([p for p in b["positions"]
                    if p["status"] == "open"]) == 15


class TestEvaluate:
    def _pos(self):
        b = _book()
        paper.open_position(b, "A.NS", 100.0, 10.0, 115.0, 92.0,
                            {"composite": 0.3})
        return b

    def test_target_win(self):
        b = self._pos()
        fills = paper.evaluate(b, {"A.NS": 120.0})
        assert fills[0]["outcome"] == "WIN" and fills[0]["pnl"] == 150.0
        assert b["cash"] == 1000000.0 - 1000.0 + 1150.0

    def test_stop_loss(self):
        b = self._pos()
        fills = paper.evaluate(b, {"A.NS": 90.0})
        assert fills[0]["outcome"] == "LOSS" and fills[0]["pnl"] == -80.0

    def test_hold(self):
        b = self._pos()
        assert paper.evaluate(b, {"A.NS": 105.0}) == []
        assert b["positions"][0]["status"] == "open"

    def test_equity(self):
        b = self._pos()
        assert paper.equity(b, {"A.NS": 110.0}) == 1000000.0 - 1000.0 + 1100.0


class TestPriceOpen:
    def test_fetches_missing_open_only(self):
        b = _book()
        paper.open_position(b, "A.NS", 100.0, 10.0, 115.0, 92.0, {})
        paper.open_position(b, "B.NS", 50.0, 1.0, 60.0, 40.0, {})
        b["positions"][1]["status"] = "closed"
        prices = {}
        fetched = []

        def fetch(sym):
            fetched.append(sym)
            return 111.0

        paper.price_open(b, prices, fetch)
        assert fetched == ["A.NS"]
        assert prices == {"A.NS": 111.0}

    def test_fetch_failure_leaves_unpriced_not_crashed(self):
        b = _book()
        paper.open_position(b, "A.NS", 100.0, 10.0, 115.0, 92.0, {})

        def fetch(sym):
            raise ConnectionError("down")

        prices = {}
        paper.price_open(b, prices, fetch)
        assert prices == {}

    def test_unpriced_position_becomes_evaluable(self):
        b = _book()
        paper.open_position(b, "A.NS", 100.0, 10.0, 115.0, 92.0, {})
        prices = {}
        paper.price_open(b, prices, lambda sym: 120.0)
        fills = paper.evaluate(b, prices)
        assert len(fills) == 1 and fills[0]["outcome"] == "WIN"


class TestAutoBuy:
    def _pick(self, sym="A.NS", px=100.0, comp=0.3):
        return {"symbol": sym, "composite": comp,
                "factors": [{"name": "momentum", "score": 0.5}],
                "plan": {"buy_low": 97.0, "buy_high": 100.0,
                         "target_low": 115.0, "invalidation": 92.0}}

    def test_buys_in_zone(self):
        b = _book()
        out = paper.auto_buy(b, [self._pick()], {"A.NS": 99.0})
        assert len(out) == 1 and b["positions"][0]["status"] == "open"

    def test_raw_snapshot_reaches_book(self):
        from finance_mcp.picks import quick_picks
        board = [{"symbol": "A.NS", "ret_3m_pct": 12.0,
                  "above_200dma": True, "price": 100.0}]
        picks = quick_picks(board, {"A.NS": 100.0})
        b = _book()
        assert paper.auto_buy(b, picks, {"A.NS": 99.0})
        raw = b["positions"][0]["snapshot"]["raw"]
        assert raw["returns_3m"] == 12.0 and "pe" in raw

    def test_top_three_only(self):
        b = _book()
        picks = [dict(self._pick(sym=f"S{i}.NS"), composite=0.25 + i * 0.05)
                 for i in range(5)]
        prices = {f"S{i}.NS": 99.0 for i in range(5)}
        out = paper.auto_buy(b, picks, prices)
        assert len(out) == 3
        assert out[0]["instrument"] == "S4.NS"

    def test_size_follows_confidence(self):
        b = _book()
        hi = dict(self._pick(sym="H.NS"), composite=0.5)
        lo = dict(self._pick(sym="L.NS"), composite=0.3)
        paper.auto_buy(b, [hi], {"H.NS": 100.0})
        paper.auto_buy(b, [lo], {"L.NS": 100.0})
        qty = {p["instrument"]: p["qty"] for p in b["positions"]}
        assert qty["H.NS"] > qty["L.NS"]

    def test_skips_out_of_zone(self):
        b = _book()
        assert paper.auto_buy(b, [self._pick()], {"A.NS": 150.0}) == []

    def test_band_edge_dust_still_buys(self):
        b = _book()
        # 100.02 is 0.02% above buy_high 100.0 — rounding dust, not a miss
        out = paper.auto_buy(b, [self._pick()], {"A.NS": 100.02})
        assert len(out) == 1

    def test_skips_weak(self):
        b = _book()
        assert paper.auto_buy(b, [self._pick(comp=0.04)],
                              {"A.NS": 99.0}) == []

    def test_cooldown_skips_recent_loser(self):
        b = _book()
        paper.open_position(b, "A.NS", 100.0, 10.0, 115.0, 92.0, {})
        paper.evaluate(b, {"A.NS": 90.0})  # LOSS, sets close_date=today
        out = paper.auto_buy(b, [self._pick()], {"A.NS": 99.0})
        assert out == []

    def test_off_switch(self):
        b = _book()
        b["auto_buy"] = False
        assert paper.auto_buy(b, [self._pick()], {"A.NS": 99.0}) == []

    def test_open_picks_do_not_starve_fresh(self):
        b = _book()
        paper.open_position(b, "A.NS", 99.0, 1.0, 115.0, 92.0, {})
        picks = [dict(self._pick(sym="A.NS"), composite=0.6),
                 dict(self._pick(sym="B.NS"), composite=0.3),
                 dict(self._pick(sym="C.NS"), composite=0.25)]
        prices = {"A.NS": 99.0, "B.NS": 99.0, "C.NS": 99.0}
        out = paper.auto_buy(b, picks, prices)
        assert [p["instrument"] for p in out] == ["B.NS", "C.NS"]


class TestQuickPicks:
    def test_lean(self):
        from finance_mcp.picks import quick_picks
        board = [{"symbol": "A.NS", "ret_3m_pct": 12.0,
                  "above_200dma": True, "price": 100.0}]
        out = quick_picks(board, {"A.NS": 100.0})
        assert len(out) == 1
        assert len(out[0]["factors"]) == 16
        assert out[0]["plan"]["buy_low"] == 97.0

    def test_skips_missing_price(self):
        from finance_mcp.picks import quick_picks
        assert quick_picks([{"symbol": "A.NS", "ret_3m_pct": 1.0,
                             "above_200dma": True, "price": 1.0}], {}) == []
