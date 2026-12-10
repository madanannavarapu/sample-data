"""Tests for ASM/GSM surveillance gate."""

from __future__ import annotations

import asyncio

import pytest

from finance_mcp import surveillance as surveil


def _run(coro):
    return asyncio.run(coro)


class TestManual:
    def test_roundtrip(self, tmp_path):
        p = tmp_path / "m.json"
        surveil.save_manual(["idea", "YESBANK"], ["suzlon"], p)
        assert surveil.manual_lists(p) == {"asm": {"IDEA", "YESBANK"},
                                           "gsm": {"SUZLON"}}

    def test_missing_file(self, tmp_path):
        assert surveil.manual_lists(tmp_path / "no.json") == {"asm": set(),
                                                               "gsm": set()}


class TestFlagged:
    def test_asm(self):
        lists = {"asm": {"IDEA"}, "gsm": set()}
        assert surveil.is_flagged("IDEA.NS", lists) == "ASM"

    def test_gsm(self):
        lists = {"asm": set(), "gsm": {"SUZLON"}}
        assert surveil.is_flagged("SUZLON", lists) == "GSM"

    def test_clean(self):
        assert surveil.is_flagged("HDFCBANK",
                                  {"asm": set(), "gsm": set()}) is None

    def test_base_suffix_stripped(self):
        lists = {"asm": {"HDFCBANK"}, "gsm": set()}
        assert surveil.is_flagged("HDFCBANK.NS", lists) == "ASM"


class TestGate:
    def _thesis(self, **kw):
        d = {"instrument": "IDEA", "direction": "\u25b2 UP",
             "buy_low": 7.0, "buy_high": 8.0, "target_low": 10.0,
             "target_high": 12.0, "hold_duration": "3M",
             "invalidation": 6.0, "confidence_bucket": "low"}
        d.update(kw)
        return d

    def test_refused_when_flagged(self, monkeypatch):
        from finance_mcp import server
        monkeypatch.setattr(surveil, "is_flagged", lambda s, l=None: "ASM")
        out = _run(server.file_thesis(**self._thesis()))
        assert "error" in out and "ASM" in out["error"]

    def test_override_proceeds(self, monkeypatch, tmp_path):
        from finance_mcp import server
        from pathlib import Path
        monkeypatch.setattr(surveil, "is_flagged", lambda s, l=None: "ASM")
        monkeypatch.setattr(server._ledger, "path",
                            Path(tmp_path) / "ledger.csv")
        monkeypatch.setattr(server._ledger, "backup_dir",
                            Path(tmp_path) / "bak")
        out = _run(server.file_thesis(**self._thesis(override=True)))
        assert out.get("ok") is True

    def test_clean_passes(self, monkeypatch, tmp_path):
        from finance_mcp import server
        from pathlib import Path
        monkeypatch.setattr(surveil, "is_flagged",
                            lambda s, l=None: None)
        monkeypatch.setattr(server._ledger, "path",
                            Path(tmp_path) / "ledger.csv")
        monkeypatch.setattr(server._ledger, "backup_dir",
                            Path(tmp_path) / "bak")
        out = _run(server.file_thesis(**self._thesis()))
        assert out.get("ok") is True
