"""Backfill locality (area) and project (building/society) for every listing.

  py categorize.py            backfill + report
  py categorize.py --dry      report what would change, write nothing
  py categorize.py --sample   print 15 random rows for eyeballing

Rows with neither are kept and shown as "Not mentioned", never deleted.
"""
import random
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
from pathlib import Path
from sqlalchemy import select, text

BACKEND = Path(__file__).resolve().parent
load_dotenv(BACKEND / ".env")

import places  # noqa: E402
import brokerage  # noqa: E402
import availability  # noqa: E402
from database import SessionLocal, engine  # noqa: E402
from models import RentalListing  # noqa: E402


def add_column() -> None:
    with engine.begin() as c:
        c.execute(text("ALTER TABLE rental_listings ADD COLUMN IF NOT EXISTS project VARCHAR(120)"))
        c.execute(text("ALTER TABLE rental_listings ADD COLUMN IF NOT EXISTS brokerage VARCHAR(40)"))
        c.execute(text("ALTER TABLE rental_listings ADD COLUMN IF NOT EXISTS posted_at TIMESTAMP"))
        c.execute(text("ALTER TABLE rental_listings ADD COLUMN IF NOT EXISTS available_from VARCHAR(40)"))
        c.execute(text("ALTER TABLE rental_listings ADD COLUMN IF NOT EXISTS last_posted_at TIMESTAMP"))
        c.execute(text("ALTER TABLE rental_listings ADD COLUMN IF NOT EXISTS repost_count INTEGER DEFAULT 1"))


def resolve(row: RentalListing) -> tuple[str | None, str | None]:
    """(locality, project) for one row."""
    text_ = row.raw_text or ""
    area = places.find_area(text_, row.city)
    proj = places.find_project(text_, row.city)
    brk = brokerage.find_brokerage(text_)
    avail = availability.find_availability(text_)

    old = (row.locality or "").strip()
    if text_ and not area and old:
        if places.looks_like_project(old):
            proj = proj or places.tidy(old)  # the old "locality" was really a building
        elif " " in old:
            area = old  # keep multi-word leftovers ("Richmond Town"); drop one-word junk

    # beegru ships its own area field; trust it unless it is a building name
    if row.source == "beegru" and old and not places.looks_like_project(old):
        area = area or old

    return area, proj, brk, avail


def backfill(dry: bool) -> None:
    changed = moved = cleared = 0
    with SessionLocal() as db:
        for row in db.scalars(select(RentalListing)):
            area, proj, brk, avail = resolve(row)
            if (area or None, proj or None, brk or None, avail or None) != (row.locality or None, row.project or None, row.brokerage or None, row.available_from or None):
                if row.locality and not area:
                    cleared += 1
                if row.locality and row.locality != area and proj:
                    moved += 1
                changed += 1
                row.locality, row.project, row.brokerage, row.available_from = area, proj, brk, avail
        if dry:
            db.rollback()
        else:
            db.commit()
    print(f"{'would change' if dry else 'changed'}={changed}  "
          f"locality->project={moved}  locality cleared={cleared}\n")


def backfill_reposts() -> None:
    with SessionLocal() as db:
        clusters = db.execute(text("""
            SELECT owner_phone, city, locality, bhk, rent, count(*) c,
                   min(posted_at) first_dt, max(posted_at) last_dt
            FROM rental_listings
            WHERE owner_phone IS NOT NULL AND locality IS NOT NULL
            GROUP BY owner_phone, city, locality, bhk, rent
            HAVING count(*) > 1
        """)).all()

        merged = 0
        for (phone, city, loc, bhk, rent, c, first_dt, last_dt) in clusters:
            rows = db.scalars(select(RentalListing).where(
                RentalListing.owner_phone == phone,
                RentalListing.city == city,
                RentalListing.locality == loc,
                RentalListing.bhk == bhk,
                RentalListing.rent == rent,
            )).all()
            if len(rows) <= 1:
                continue
            def score(r):
                return (sum(1 for v in (r.rent, r.deposit, r.area_sqft, r.owner_phone,
                                       r.locality, r.project, r.brokerage, r.media_path,
                                       r.available_from) if v is not None), r.id)
            keep = max(rows, key=score)
            for r in rows:
                if r.id == keep.id:
                    r.repost_count = len(rows)
                    r.posted_at = first_dt or r.posted_at or r.first_seen
                    r.last_posted_at = last_dt or r.last_posted_at or r.last_seen
                else:
                    db.delete(r)
                    merged += 1

        db.execute(text("""
            UPDATE rental_listings
            SET repost_count = COALESCE(repost_count, 1),
                last_posted_at = COALESCE(last_posted_at, posted_at, first_seen),
                posted_at = COALESCE(posted_at, first_seen)
            WHERE repost_count IS NULL
        """))
        db.execute(text("UPDATE rental_listings SET posted_at = first_seen WHERE posted_at IS NULL"))
        db.execute(text("UPDATE rental_listings SET last_posted_at = posted_at WHERE last_posted_at IS NULL"))
        db.execute(text("UPDATE rental_listings SET repost_count = 1 WHERE repost_count IS NULL"))
        db.commit()
        print("merged %d duplicate rows; %d clusters collapsed" % (merged, len(clusters)))


def report() -> None:

    with SessionLocal() as db:
        rows = db.execute(text("""
            SELECT city,
                   count(*) AS total,
                   count(locality) AS with_area,
                   count(project) AS with_project,
                   count(*) FILTER (WHERE locality IS NOT NULL AND project IS NOT NULL) AS both,
                   count(*) FILTER (WHERE locality IS NULL AND project IS NULL) AS neither
            FROM rental_listings GROUP BY city ORDER BY city""")).all()

        print(f"{'city':<11}{'total':>7}{'area':>7}{'project':>9}{'both':>7}{'neither':>9}")
        for city, total, area, proj, both, neither in rows:
            print(f"{city:<11}{total:>7}{area:>7}{proj:>9}{both:>7}{neither:>9}")

        for city in ("bangalore", "pune", "delhi"):
            top = db.execute(text("""
                SELECT locality, count(*) n FROM rental_listings
                WHERE city = :c AND locality IS NOT NULL
                GROUP BY locality ORDER BY n DESC, locality LIMIT 8"""), {"c": city}).all()
            if top:
                print(f"\n{city} top areas: " + ", ".join(f"{a} ({n})" for a, n in top))

        proj = db.execute(text("""
            SELECT project, city, count(*) n FROM rental_listings
            WHERE project IS NOT NULL GROUP BY project, city
            ORDER BY n DESC, project LIMIT 10""")).all()
        print("\ntop projects: " + ", ".join(f"{p} [{c[:3]}] ({n})" for p, c, n in proj))

        brk = db.execute(text("""
            SELECT brokerage, count(*) n FROM rental_listings GROUP BY brokerage ORDER BY n DESC""")).all()
        print("brokerage: " + ", ".join(f"{b or 'Not mentioned'} ({n})" for b, n in brk))


def sample(n: int = 15) -> None:
    with SessionLocal() as db:
        rows = db.scalars(select(RentalListing)).all()
    for r in random.sample(rows, min(n, len(rows))):
        print(f"[{r.city:<9}] area={r.locality or 'Not mentioned':<22} "
              f"project={r.project or 'Not mentioned'}")


if __name__ == "__main__":
    if "--sample" in sys.argv:
        sample()
        sys.exit()
    add_column()
    backfill("--dry" in sys.argv)
    if "--dry" not in sys.argv:
        backfill_reposts()
        report()
