"""Tests for finance_mcp ledger + thesis — M3: the moat."""

from __future__ import annotations

import csv
import os
import tempfile

import pytest

from finance_mcp.ledger import Ledger, Thesis, LedgerRow, OUTCOMES
from finance_mcp.thesis import capture_thesis


# helpers -------------------------------------------------------------------

def _tmp_ledger():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "ledger.csv")
    return Ledger(path=path, backup_dir=os.path.join(d, "backup"))


def _thesis(**kw):
    defaults = dict(
        instrument="HDFCBANK", direction="▲ UP",
        buy_low=1640.0, buy_high=1690.0,
        target_low=1850.0, target_high=1900.0,
        hold_duration="2-4 months", invalidation=1590.0,
        confidence_bucket="moderate",
    )
    defaults.update(kw)
    return capture_thesis(**defaults)


# ledger --------------------------------------------------------------------

class TestLedger:
    def test_append_reads_back(self):
        L = _tmp_ledger()
        t = _thesis()
        tid = L.append(t)
        row = L.get(tid)
        assert row is not None
        assert row.instrument == "HDFCBANK"
        assert row.outcome is None

    def test_atomic_write(self):
        L = _tmp_ledger()
        t = _thesis()
        L.append(t)
        with open(L.path, encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader)
            rows = list(reader)
        assert header[0] == "thesis_id"
        assert len(rows) == 1

    def test_pending(self):
        L = _tmp_ledger()
        L.append(_thesis())
        assert len(L.pending()) == 1
        assert len(L.resolved()) == 0

    def test_resolve(self):
        L = _tmp_ledger()
        t = _thesis()
        tid = L.append(t)
        row = L.resolve(tid, "HIT(early)", actual_return=9.1)
        assert row.outcome == "HIT(early)"
        assert row.actual_return == 9.1
        assert row.resolution_date is not None

    def test_resolve_idempotent(self):
        L = _tmp_ledger()
        t = _thesis()
        tid = L.append(t)
        L.resolve(tid, "horizon")
        with pytest.raises(ValueError):
            L.resolve(tid, "STOPPED")

    def test_bad_outcome(self):
        L = _tmp_ledger()
        t = _thesis()
        tid = L.append(t)
        with pytest.raises(ValueError):
            L.resolve(tid, "GREAT")

    def test_not_found(self):
        L = _tmp_ledger()
        with pytest.raises(KeyError):
            L.resolve("MISSING", "horizon")

    def test_backup_created(self):
        L = _tmp_ledger()
        L.append(_thesis())
        assert L._backup_made is True
        backups = list(L.backup_dir.glob("*.csv"))
        assert len(backups) == 1

    def test_all(self):
        L = _tmp_ledger()
        L.append(_thesis())
        L.append(_thesis(instrument="INFY"))
        assert len(L.all()) == 2

    def test_ledger_csv_header(self):
        L = _tmp_ledger()
        with open(L.path, encoding="utf-8") as f:
            header = next(csv.reader(f))
        assert header == ["thesis_id", "date_filed", "instrument", "direction", "horizon",
                          "current_price", "buy_low", "buy_high", "target_low", "target_high",
                          "hold_duration", "invalidation", "expected_down_pct", "risk_reward",
                          "position_size", "confidence_raw", "confidence_bucket",
                          "confidence_calibrated", "drivers", "evidence", "event_note",
                          "resolution_date", "outcome", "actual_return", "source", "filed_ts"]


# thesis --------------------------------------------------------------------

class TestCapture:
    def test_computed_fields(self):
        t = _thesis()
        assert t.expected_down_pct < 0  # invalidation below entry
        assert t.risk_reward > 0
        assert t.position_size == 1.5

    def test_expected_down_pct(self):
        t = _thesis(buy_low=1640.0, buy_high=1690.0, invalidation=1590.0)
        entry_mid = 1665.0
        assert abs(t.expected_down_pct - round((1590-1665)/1665*100, 2)) < 0.01

    def test_risk_reward(self):
        t = _thesis(buy_low=1640.0, buy_high=1690.0, target_low=1850.0, target_high=1900.0,
                    invalidation=1590.0)
        assert t.risk_reward > 0

    def test_confidence_raw_map(self):
        t = _thesis(confidence_bucket="high")
        assert t.confidence_raw == 80.0
        t2 = _thesis(confidence_bucket="low")
        assert t2.confidence_raw == 55.0

    def test_current_price_defaults_to_entry_mid(self):
        t = _thesis()
        assert t.current_price == 1665.0

    def test_current_price_explicit(self):
        t = _thesis(current_price=1712.0)
        assert t.current_price == 1712.0

    def test_invalidation_above_buy_raises(self):
        with pytest.raises(ValueError):
            _thesis(buy_low=1640.0, buy_high=1690.0, invalidation=1700.0)

    def test_bad_confidence_raises(self):
        with pytest.raises(ValueError):
            _thesis(confidence_bucket="super")

    def test_bad_direction_raises(self):
        with pytest.raises(ValueError):
            _thesis(direction="sideways")
