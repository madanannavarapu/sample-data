"""Append-only ledger with atomic writes and session-start backups.

Every prediction lives here exactly once. Writes are atomic (temp +
rename). At session start a backup copy is made. Resolution uses the
uniform rule: last price/NAV dated on-or-before the trigger
(expiry OR invalidation); the actual date used is stored per row.

Outcomes: HIT(early) · STOPPED · horizon.
"""

from __future__ import annotations

import csv
import datetime as _dt
import os
import shutil
from dataclasses import dataclass, asdict, field
from pathlib import Path

LEDGER_CSV = "ledger.csv"
BACKUP_DIR = "ledger_backup"

HEADER = [
    "thesis_id", "date_filed", "instrument", "direction", "horizon",
    "current_price", "buy_low", "buy_high", "target_low", "target_high",
    "hold_duration", "invalidation", "expected_down_pct", "risk_reward",
    "position_size", "confidence_raw", "confidence_bucket",
    "confidence_calibrated", "drivers", "evidence", "event_note",
    "resolution_date", "outcome", "actual_return", "source", "filed_ts",
]

OUTCOMES = {"HIT(early)", "STOPPED", "horizon"}


@dataclass
class Thesis:
    instrument: str
    direction: str  # ▲ UP / ▼ DOWN
    horizon: str  # e.g. "2-4 months"
    current_price: float
    buy_low: float
    buy_high: float
    target_low: float
    target_high: float
    hold_duration: str
    invalidation: float  # SELL rule: close below → exit
    expected_down_pct: float
    risk_reward: float
    position_size: float  # % of portfolio
    confidence_raw: float
    confidence_bucket: str  # low|moderate|high
    confidence_calibrated: float | None = None
    drivers: str = ""
    evidence: str = ""
    event_note: str = ""
    thesis_id: str | None = None
    date_filed: str = field(default_factory=lambda: _dt.date.today().isoformat())
    resolution_date: str | None = None
    outcome: str | None = None
    actual_return: float | None = None
    filed_ts: str = field(default_factory=lambda: _dt.datetime.now().isoformat())
    source: str = "session"


@dataclass
class LedgerRow:
    thesis_id: str
    date_filed: str
    instrument: str
    direction: str
    horizon: str
    current_price: float
    buy_low: float
    buy_high: float
    target_low: float
    target_high: float
    hold_duration: str
    invalidation: float
    expected_down_pct: float
    risk_reward: float
    position_size: float
    confidence_raw: float
    confidence_bucket: str
    confidence_calibrated: float | None
    drivers: str
    evidence: str
    event_note: str
    resolution_date: str | None
    outcome: str | None
    actual_return: float | None
    source: str
    filed_ts: str


class Ledger:
    """Append-only ledger stored as CSV."""

    def __init__(self, path: str = LEDGER_CSV, backup_dir: str = BACKUP_DIR) -> None:
        self.path = Path(path)
        self.backup_dir = Path(backup_dir)
        self._backup_made = False
        if not self.path.exists():
            self._write_header()

    # -- core ----------------------------------------------------------------

    def append(self, row: Thesis | LedgerRow) -> str:
        """Atomically append *row* and return its thesis_id."""
        if isinstance(row, Thesis):
            if row.thesis_id is None:
                row.thesis_id = _next_id()
            to_write = asdict(row)
        else:
            to_write = asdict(row)
            row.thesis_id = to_write["thesis_id"]
        # ensure header exists
        if not self.path.exists() or self.path.stat().st_size == 0:
            self._write_header()
        # atomic write: temp + rename
        tmp = self.path.with_suffix(".csv.tmp")
        write_all = []
        if self.path.exists():
            with self.path.open(newline="", encoding="utf-8") as f:
                write_all = list(csv.reader(f))
        write_all.append([to_write[h] for h in HEADER])
        with tmp.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerows(write_all)
        os.replace(tmp, self.path)  # atomic on Windows
        self._ensure_backup()
        return row.thesis_id

    def resolve(
        self,
        thesis_id: str,
        outcome: str,
        actual_return: float | None = None,
        resolution_date: str | None = None,
    ) -> LedgerRow:
        """Mark thesis resolved with *outcome* (HIT(early)|STOPPED|horizon).

        Resolution date = last price/NAV dated on-or-before the trigger,
        stored as the actual date used. Immutable after write.
        """
        if outcome not in OUTCOMES:
            raise ValueError(f"bad outcome '{outcome}' — use {OUTCOMES}")
        rows = self._read()
        target = next((r for r in rows if r["thesis_id"] == thesis_id), None)
        if target is None:
            raise KeyError(f"thesis {thesis_id} not found")
        if target["outcome"] is not None:
            raise ValueError(f"thesis {thesis_id} already resolved ({target['outcome']})")
        target["outcome"] = outcome
        target["actual_return"] = actual_return
        target["resolution_date"] = resolution_date or _dt.date.today().isoformat()
        # rewrite atomically
        self._rewrite([target] + [r for r in rows if r["thesis_id"] != thesis_id])
        return LedgerRow(**target)

    # -- queries -------------------------------------------------------------

    def get(self, thesis_id: str) -> LedgerRow | None:
        rows = self._read()
        r = next((r for r in rows if r["thesis_id"] == thesis_id), None)
        return LedgerRow(**r) if r else None

    def pending(self) -> list[LedgerRow]:
        return [LedgerRow(**r) for r in self._read() if r["outcome"] is None]

    def resolved(self) -> list[LedgerRow]:
        return [LedgerRow(**r) for r in self._read() if r["outcome"] is not None]

    def all(self) -> list[LedgerRow]:
        return [LedgerRow(**r) for r in self._read()]

    # -- internals -----------------------------------------------------------

    def _read(self) -> list[dict]:
        if not self.path.exists():
            return []
        with self.path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        # CSV stores optional fields as empty strings; treat "" as None
        for r in rows:
            for k, v in r.items():
                if v == "":
                    r[k] = None
        return rows

    def _rewrite(self, rows: list[dict]) -> None:
        tmp = self.path.with_suffix(".csv.tmp")
        with tmp.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(HEADER)
            for r in rows:
                w.writerow([r[h] for h in HEADER])
        os.replace(tmp, self.path)

    def _write_header(self) -> None:
        tmp = self.path.with_suffix(".csv.tmp")
        with tmp.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(HEADER)
        os.replace(tmp, self.path)

    def _ensure_backup(self) -> None:
        """Copy ledger to ledger_backup/ once per session."""
        if self._backup_made:
            return
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        ts = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        dst = self.backup_dir / f"ledger_backup_{ts}.csv"
        shutil.copy2(self.path, dst)
        self._backup_made = True


def _next_id() -> str:
    """Simple sequential thesis id."""
    return f"T{_dt.datetime.now().strftime('%Y%m%d%H%M%S%f')}"
