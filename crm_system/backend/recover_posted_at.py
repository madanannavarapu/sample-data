"""Recover posted_at (source post date) for existing listings.

  py recover_posted_at.py            run both beegru + telegram
  py recover_posted_at.py --beegru   only beegru
  py recover_posted_at.py --telegram only telegram
"""
import json
import sys
import urllib.request
from datetime import datetime

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from dotenv import load_dotenv
load_dotenv(".env")

from sqlalchemy import select
from database import SessionLocal
from models import RentalListing as R


def recover_beegru() -> int:
    n = 0
    with SessionLocal() as db:
        rows = db.scalars(select(R).where(R.source == "beegru")).all()
        for r in rows:
            try:
                req = urllib.request.Request(
                    "https://beegru.com/api/properties/cards/" + str(r.source_ref),
                    headers={"User-Agent": "Mozilla/5.0"},
                )
                with urllib.request.urlopen(req, timeout=20) as resp:
                    pd = json.load(resp).get("property_data", {})
                ca = pd.get("created_at")
                if ca:
                    r.posted_at = datetime.fromisoformat(ca.replace("Z", "+00:00")).replace(tzinfo=None)
                    n += 1
            except Exception as e:
                print("beegru err", r.source_ref, type(e).__name__)
        db.commit()
    print("beegru recovered:", n)
    return n


def recover_telegram() -> int:
    import asyncio
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root has tg.py
    from tg import _client, _env

    async def run():
        e = _env()
        n = 0
        async with _client(e) as c:
            with SessionLocal() as db:
                rows = db.scalars(select(R).where(R.source.like("telegram:%"))).all()
                # group by channel
                by_chan: dict[str, list] = {}
                for r in rows:
                    by_chan.setdefault(r.source, []).append(r)
                for src, rs in by_chan.items():
                    chan = src.split(":", 1)[1]
                    try:
                        ent = await c.get_entity(int(chan) if chan.lstrip("-").isdigit() else chan)
                    except Exception:
                        # resolve by username
                        try:
                            ent = await c.get_entity(chan if chan.startswith("@") else "@" + chan)
                        except Exception as ex:
                            print("cannot resolve", chan, type(ex).__name__)
                            continue
                    ids = [int(r.source_ref) for r in rs if r.source_ref and r.source_ref.isdigit()]
                    # telegram get_messages with ids
                    msgs = await c.get_messages(ent, ids=ids)
                    # msgs may be a single or list
                    if not isinstance(msgs, list):
                        msgs = [msgs]
                    date_map = {m.id: m.date for m in msgs if m is not None}
                    for r in rs:
                        try:
                            mid = int(r.source_ref)
                        except (TypeError, ValueError):
                            continue
                        d = date_map.get(mid)
                        if d:
                            r.posted_at = d.replace(tzinfo=None)
                            n += 1
                db.commit()
        print("telegram recovered:", n)
        return n

    return asyncio.run(run())


if __name__ == "__main__":
    if "--beegru" in sys.argv:
        recover_beegru()
    elif "--telegram" in sys.argv:
        recover_telegram()
    else:
        recover_beegru()
        recover_telegram()
    # fallback: any row still missing posted_at gets first_seen
    with SessionLocal() as db:
        missing = db.query(R).filter(R.posted_at.is_(None)).count()
        db.execute(__import__("sqlalchemy").text(
            "UPDATE rental_listings SET posted_at = first_seen WHERE posted_at IS NULL"))
        db.commit()
        print("fallback filled (posted_at=first_seen) for remaining:", missing)
