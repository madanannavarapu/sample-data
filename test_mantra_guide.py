"""
Mantra Guide tab tests (presentation content only)
==================================================
Proves the Guide tab exists, is wired to existing /api/muhurat for the
Brahma Muhurta line, carries the repo-verbatim mantra/deity content,
and degrades safely. No backend, engine, or contract changes involved.

Run: py -m pytest test_mantra_guide.py -q  (requires node.exe)
"""

import os
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(ROOT, "vedic_astrology", "web", "templates", "index.html")
HARNESS = os.path.join(ROOT, "mantra_guide_check.mjs")

needs_node = pytest.mark.skipif(
    shutil.which("node") is None and shutil.which("node.exe") is None,
    reason="node is required for guide checks",
)


def _template():
    with open(TEMPLATE, encoding="utf-8") as fh:
        return fh.read()


def test_01_guide_tab_present_and_existing_tabs_intact():
    """Guide button/pane/branch/fetch exist; all prior tabs untouched."""
    tpl = _template()
    assert 'data-tab="mantra"' in tpl
    assert 'id="tab-mantra"' in tpl
    assert "tabName === 'mantra'" in tpl
    assert "fetch('/api/muhurat'" in tpl
    for tab in ("report", "chart", "profile", "birthfacts", "dasha", "yogas",
                "doshas", "predictions", "muhurat", "remedies", "procedures",
                "overview", "family"):
        assert f'data-tab="{tab}"' in tpl


def test_02_guide_content_and_runtime():
    """Node harness: wiring, verbatim mantra/deity content, success +
    failure paths of the Brahma-time fetch."""
    node = shutil.which("node") or shutil.which("node.exe")
    if node is None:
        pytest.skip("node is required for guide checks")
    proc = subprocess.run(
        [node, HARNESS, TEMPLATE],
        capture_output=True, text=True, timeout=120,
    )
    print(proc.stdout)
    assert proc.returncode == 0, proc.stdout + proc.stderr
