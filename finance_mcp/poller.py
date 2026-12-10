"""Universe poller — turns on-demand fetches into monitoring.

Reads the universe from watchlist.json (stocks + MF schemes), refreshes
each through the real fetchers on a daemon thread, then re-checks alerts
for already-ranked calls matching the universe. Failures are counted,
never silent — the last poll report always says what worked and what
didn't.
"""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

CONFIG_PATH = Path(__file__).with_name("watchlist.json")


def load_universe(path: Path | None = None) -> dict:
    """Read universe config; fall back to a minimal default."""
    p = path or CONFIG_PATH
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"stocks": [], "schemes": [],
                "poll_interval_s": 900}


def save_universe(uni: dict, path: Path | None = None) -> None:
    """Write universe config atomically."""
    p = path or CONFIG_PATH
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(uni, indent=1), encoding="utf-8")
    tmp.replace(p)


def add_symbol(uni: dict, kind: str, value: str) -> bool:
    """Add a stock symbol or scheme code. Returns False if dup/invalid."""
    value = value.strip()
    if kind == "stock":
        if not value or value in uni.setdefault("stocks", []):
            return False
        uni["stocks"].append(value.upper())
        return True
    try:
        code = int(value)
    except (ValueError, TypeError):
        return False
    if code in uni.setdefault("schemes", []):
        return False
    uni["schemes"].append(code)
    return True


def remove_symbol(uni: dict, kind: str, value: str) -> bool:
    """Remove a stock symbol or scheme code. Returns False if absent."""
    key = "stocks" if kind == "stock" else "schemes"
    target = value.strip().upper() if kind == "stock" else None
    if target is None:
        try:
            target = int(value.strip())
        except (ValueError, TypeError):
            return False
    if target in uni.get(key, []):
        uni[key].remove(target)
        return True
    return False


def _base(symbol: str) -> str:
    return symbol.split(".")[0].split("^")[-1]


@dataclass
class PollReport:
    started_ts: float = 0.0
    stocks_ok: int = 0
    stocks_err: int = 0
    schemes_ok: int = 0
    schemes_err: int = 0
    alerts_fired: int = 0
    errors: list[str] = field(default_factory=list)


class Poller:
    """Refresh universe + re-check alerts. Fetcher fns injected for tests."""

    def __init__(self,
                 quote_fn: Callable[[str], Any],
                 nav_fn: Callable[[int], Any],
                 ranked_fn: Callable[[], list] | None = None,
                 alert_fn: Callable[[Any], list] | None = None,
                 rules_fn: Callable[[dict], int] | None = None,
                 paper_fn: Callable[[dict], int] | None = None,
                 sweep_fn: Callable[[], int] | None = None,
                 interval_s: float = 900) -> None:
        self.quote_fn = quote_fn
        self.nav_fn = nav_fn
        self.ranked_fn = ranked_fn or (lambda: [])
        self.alert_fn = alert_fn or (lambda call: [])
        self.rules_fn = rules_fn or (lambda prices: 0)
        self.paper_fn = paper_fn or (lambda prices: 0)
        self.sweep_fn = sweep_fn or (lambda: 0)
        self.sweep_day = ""
        self.last_navs: dict[str, float] = {}
        self.interval_s = interval_s
        self.last: PollReport | None = None
        self.polls = 0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def poll_once(self, universe: dict | None = None) -> PollReport:
        uni = universe or load_universe()
        rep = PollReport(started_ts=time.time())
        prices: dict[str, float] = {}
        for sym in uni.get("stocks", []):
            try:
                value, _, _ = self.quote_fn(sym)
                prices[sym] = float(value)
                rep.stocks_ok += 1
            except Exception as e:
                rep.stocks_err += 1
                rep.errors.append(f"{sym}: {e}")
        for code in uni.get("schemes", []):
            try:
                value, _, _ = self.nav_fn(int(code))
                self.last_navs[f"NAV:{code}"] = float(value)
                rep.schemes_ok += 1
            except Exception as e:
                rep.schemes_err += 1
                rep.errors.append(f"scheme {code}: {e}")
        watched = {_base(s) for s in uni.get("stocks", [])}
        for call in self.ranked_fn():
            if getattr(call, "instrument", "") in watched:
                rep.alerts_fired += len(self.alert_fn(call))
        today = time.strftime("%Y-%m-%d")
        if self.sweep_fn and self.sweep_day != today:
            try:
                self.sweep_fn()
                self.sweep_day = today
            except Exception as e:
                rep.errors.append(f"sweep: {e}")
        try:
            rep.alerts_fired += self.rules_fn(prices)
        except Exception as e:
            rep.errors.append(f"rules: {e}")
        try:
            rep.alerts_fired += self.paper_fn(prices)
        except Exception as e:
            rep.errors.append(f"paper: {e}")
        self.last = rep
        self.polls += 1
        return rep

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        while not self._stop.wait(self.interval_s):
            try:
                self.poll_once()
            except Exception:
                continue
