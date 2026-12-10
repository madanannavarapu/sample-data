"""
SPEC 8 Phase 3 P3 tests: Report tab UI (template + renderer)
============================================================
Proves the Report tab exists and is wired to POST /api/report only,
and proves displayReport renders full, partial, and minimal payloads
without crashing (node harness on real backend output).

Run: py -m pytest test_report_ui.py -q  (requires node.exe)
"""

import json
import os
import shutil
import subprocess
import tempfile
from unittest.mock import patch

import pytest

from vedic_astrology.web.app import app

ROOT = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(ROOT, "vedic_astrology", "web", "templates", "index.html")
HARNESS = os.path.join(ROOT, "report_ui_check.mjs")

client = app.test_client()

_BIRTH = {
    "birth_datetime": "1990-01-15T10:30",
    "latitude": 28.6139,
    "longitude": 77.2090,
    "timezone": "Asia/Kolkata",
    "place_name": "Delhi",
}

needs_node = pytest.mark.skipif(
    shutil.which("node") is None and shutil.which("node.exe") is None,
    reason="node is required for renderer checks",
)


def _template():
    with open(TEMPLATE, encoding="utf-8") as fh:
        return fh.read()


def test_01_report_tab_wired_in_template():
    """Button, pane, dispatch branch, inputs, and single-API fetch exist;
    no existing tab wiring disturbed."""
    tpl = _template()
    assert 'data-tab="report"' in tpl
    assert 'id="tab-report"' in tpl and 'id="reportResult"' in tpl
    assert "tabName === 'report'" in tpl
    assert "fetch('/api/report'" in tpl
    assert "function displayReport(data)" in tpl
    for tab in ("chart", "dasha", "yogas", "doshas", "predictions",
                "muhurat", "remedies", "overview", "family", "birthfacts", "procedures"):
        assert f'data-tab="{tab}"' in tpl


def _run_harness(payload):
    node = shutil.which("node") or shutil.which("node.exe")
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
        json.dump(payload, fh, default=str)
        path = fh.name
    try:
        proc = subprocess.run(
            [node, HARNESS, TEMPLATE, path],
            capture_output=True, text=True, timeout=120,
        )
        print(proc.stdout)
        assert proc.returncode == 0, proc.stdout + proc.stderr
    finally:
        os.unlink(path)


@needs_node
def test_02_full_report_renders():
    """Live full payload renders every section."""
    resp = client.post("/api/report", json=dict(_BIRTH))
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["status"] == "ok"
    _run_harness(payload)


@needs_node
def test_03_partial_report_renders():
    """Partial payload keeps successful sections and marks the failure."""
    with patch("vedic_astrology.report.PanchangaEngine", side_effect=RuntimeError("ephemeris down")):
        resp = client.post("/api/report", json=dict(_BIRTH))
    payload = resp.get_json()
    assert payload["status"] == "partial"
    assert payload["sections"]["panchanga"]["status"] == "error"
    _run_harness(payload)


@needs_node
def test_04_minimal_report_renders():
    """Handcrafted sparse payload (errors, empties, nulls) cannot crash."""
    payload = {
        "status": "partial",
        "input": {"birth_datetime": None, "timezone": None, "latitude": None,
                  "longitude": None, "place_name": None},
        "sections": {
            "chart": {"status": "error", "error": "no chart"},
            "dasha": {"status": "ok", "data": {}},
            "yogas": {"status": "ok", "data": {"yogas": []}},
            "doshas": {"status": "ok", "data": {"doshas": []}},
            "birth_facts": {"status": "ok", "data": {"facts": {"abhukta_mula": "unknown"}, "rules": []}},
            "panchanga": {"status": "error", "error": "down"},
            "muhurta": {"status": "ok", "data": {"windows": [], "factors": {}}},
            "remedies": {"status": "ok", "data": {"remedies": {}}},
            "procedures": {"status": "ok", "data": {"procedures": []}},
        },
        "warnings": [],
        "provenance": [],
        "meta": {"report_version": "1", "computed_at": None},
    }
    _run_harness(payload)
