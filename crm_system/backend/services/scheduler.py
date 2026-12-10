"""Ingest schedule: Telegram once a day, Beegru once a week.

Runs inside the API process, so it only fires while the CRM is up; a missed day or week
runs as soon as the backend next starts. Last successful run lives in logs/ingest_state.json.
A logon scheduled task runs the same state check via `run_ingest.cmd due`, so a day with
the API down still gets its fetch. Every run appends one line to logs/ingest.log.
"""
import json
import os
import sys
import threading
from datetime import datetime
from pathlib import Path

STATE = Path(__file__).resolve().parent.parent / "logs" / "ingest_state.json"
POLL_SECONDS = 30 * 60


def _log(msg: str) -> None:
    # failures used to vanish into the API console; one line per run on disk
    try:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        with (STATE.parent / "ingest.log").open("a", encoding="utf-8") as fh:
            fh.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")
    except OSError:
        pass


def _load() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _run_telegram() -> None:
    import asyncio
    import ingest_telegram
    ingest_telegram.DOWNLOAD_MEDIA = True
    asyncio.run(ingest_telegram.ingest())


def _run_beegru() -> None:
    import ingest_beegru
    ingest_beegru.main()


def run_due() -> list[str]:
    """Run whatever is due now and return the jobs that ran."""
    now = datetime.now()
    state = _load()
    ran = []
    if state.get("telegram") != now.date().isoformat():
        _run_telegram()
        state["telegram"] = now.date().isoformat()
        _save(state)
        ran.append("telegram")
    if state.get("beegru_week") != now.strftime("%G-W%V"):
        _run_beegru()
        state["beegru_week"] = now.strftime("%G-W%V")
        _save(state)
        ran.append("beegru")
    # expire tenant requirements older than 14 days
    try:
        from datetime import timedelta
        from sqlalchemy import text
        from database import SessionLocal
        with SessionLocal() as db:
            db.execute(text("UPDATE tenant_requirements SET status='expired' WHERE status='active' AND posted_at < :cutoff"),
                       {"cutoff": now - timedelta(days=14)})
            db.commit()
    except Exception:
        pass
    return ran


def status() -> dict:
    return _load()


def _loop() -> None:
    while True:
        try:
            ran = run_due()
            if ran:
                print(f"[ingest] ran: {', '.join(ran)}")
                _log(f"ran: {', '.join(ran)}")
        except Exception as e:  # a failed fetch must not kill the schedule
            print(f"[ingest] failed: {type(e).__name__}: {e}")
            _log(f"failed: {type(e).__name__}: {e}")
        threading.Event().wait(POLL_SECONDS)


def start() -> None:
    if os.getenv("INGEST_SCHEDULE", "1") != "1":
        return
    threading.Thread(target=_loop, name="ingest-scheduler", daemon=True).start()


if __name__ == "__main__":
    if "--run-due" in sys.argv:
        # scheduled entry point: same state check, exit 1 on failure.
        # sys.path insert = cwd-independent (tasks start in System32)
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parent.parent / ".env")
        try:
            ran = run_due()
            _log(f"ran: {', '.join(ran)}" if ran else "nothing due")
        except Exception as e:
            _log(f"failed: {type(e).__name__}: {e}")
            raise SystemExit(1)
        raise SystemExit(0)

    # py services/scheduler.py  -- checks the due logic without touching the network
    import tempfile

    STATE = Path(tempfile.mkdtemp()) / "state.json"
    ran: list[str] = []
    _run_telegram = lambda: ran.append("telegram")  # noqa: E731
    _run_beegru = lambda: ran.append("beegru")  # noqa: E731

    assert run_due() == ["telegram", "beegru"], ran
    assert run_due() == [], "a second call on the same day must be a no-op"
    assert _load()["telegram"] == datetime.now().date().isoformat()
    assert _load()["beegru_week"] == datetime.now().strftime("%G-W%V")
    STATE.write_text("{}", encoding="utf-8")  # wiped state re-runs both
    assert run_due() == ["telegram", "beegru"], ran
    print("selfcheck ok")
