"""Tests for XIRR calculator."""

from __future__ import annotations

import pytest

from finance_mcp.xirr import xirr


class TestXirr:
    def test_simple_10pct(self):
        assert xirr([("2024-01-01", -1000.0),
                     ("2025-01-01", 1100.0)]) == pytest.approx(0.1, abs=1e-3)

    def test_sip_style(self):
        r = xirr([("2024-01-01", -10000.0), ("2024-07-01", -10000.0),
                  ("2025-01-01", 22000.0)])
        assert 0.1 < r < 0.25

    def test_loss(self):
        assert xirr([("2024-01-01", -1000.0),
                     ("2025-01-01", 900.0)]) == pytest.approx(-0.1, abs=1e-3)

    def test_needs_two_flows(self):
        with pytest.raises(ValueError):
            xirr([("2024-01-01", -100.0)])

    def test_needs_sign_change(self):
        with pytest.raises(ValueError):
            xirr([("2024-01-01", -100.0), ("2025-01-01", -50.0)])
