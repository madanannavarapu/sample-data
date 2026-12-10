"""ASM/GSM surveillance gate — Additional/Graded Surveillance Measure.

NSE/BSE publish ASM/GSM lists; exchange endpoints change often, so this
module tries a live fetch and degrades honestly to an empty list plus a
manual list the user maintains (broker circulars, news). Every list
carries its source — nothing is ever silently treated as clean.

Gate rule (arch doc M7): an ASM/GSM-flagged instrument refuses new
theses unless override=True is passed explicitly.
"""

from __future__ import annotations

import json
from pathlib import Path

import requests

_MANUAL_PATH = Path(__file__).with_name("surveil_manual.json")
_HEADERS = {"User-Agent": "finance-mcp/0.1.0"}
_CANDIDATES = [
    ("asm", "https://archives.nseindia.com/content/equities/eq_ASM_LTST.csv"),
    ("gsm", "https://archives.nseindia.com/content/equities/eq_GSM_LTST.csv"),
]


def _fetch_csv(url: str) -> set[str]:
    r = requests.get(url, headers=_HEADERS, timeout=15)
    if r.status_code != 200:
        raise ConnectionError(f"surveillance HTTP {r.status_code}")
    syms: set[str] = set()
    for line in r.text.splitlines()[1:]:
        parts = [p.strip().strip('"').upper() for p in line.split(",")]
        if parts and parts[0].isalpha():
            syms.add(parts[0])
    return syms


def manual_lists(path: Path | None = None) -> dict[str, set[str]]:
    """User-maintained flags. Returns {'asm': set, 'gsm': set}."""
    p = path or _MANUAL_PATH
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return {"asm": {s.upper() for s in data.get("asm", [])},
                "gsm": {s.upper() for s in data.get("gsm", [])}}
    except (OSError, ValueError):
        return {"asm": set(), "gsm": set()}


def save_manual(asm: list[str], gsm: list[str],
                path: Path | None = None) -> None:
    p = path or _MANUAL_PATH
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps({"asm": sorted(s.upper() for s in asm),
                               "gsm": sorted(s.upper() for s in gsm)},
                              indent=1), encoding="utf-8")
    tmp.replace(p)


def live_lists() -> dict:
    """Attempt exchange fetch. Always reports per-list source + ok flag."""
    out: dict = {"asm": set(), "gsm": set(), "sources": {}, "ok": False}
    for name, url in _CANDIDATES:
        try:
            out[name] = _fetch_csv(url)
            out["sources"][name] = "nse-archives"
            out["ok"] = True
        except Exception:
            out["sources"][name] = "unavailable"
    man = manual_lists()
    out["asm"] |= man["asm"]
    out["gsm"] |= man["gsm"]
    out["sources"]["manual"] = "surveil_manual.json"
    return out


def _base(symbol: str) -> str:
    return symbol.split(".")[0].split("^")[-1].upper()


def is_flagged(symbol: str, lists: dict | None = None) -> str | None:
    """Return 'ASM'/'GSM' if flagged, else None."""
    lists = lists if lists is not None else live_lists()
    base = _base(symbol)
    if base in lists.get("asm", set()):
        return "ASM"
    if base in lists.get("gsm", set()):
        return "GSM"
    return None
