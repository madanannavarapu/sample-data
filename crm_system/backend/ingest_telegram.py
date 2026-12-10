"""Ingest rental listings from public Telegram channels into the CRM.

Read-only: resolves channels by @username, never joins, never writes to Telegram.
Run:  py ingest_telegram.py            (ingest)
      py ingest_telegram.py --selfcheck (parser checks only, no network)
"""
import asyncio
import hashlib
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BACKEND = Path(__file__).resolve().parent
ROOT = BACKEND.parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(BACKEND / ".env")

# (city, channel ref). Only channels measured as alive; add new ones only after measuring.
CHANNELS = [
    ("delhi", "Flatsandflatmates"),
    ("pune", "punefreehomesflats"),
    ("bangalore", -1001303149708),
]
LIMIT = 200  # messages per channel
DOWNLOAD_MEDIA = "--media" in sys.argv  # the scheduler turns this on for unattended runs

import hashlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MEDIA_DIR = BASE_DIR / "media"

WANTED = re.compile(r"flat\s*required|looking for (a |an )?(flat|house|room)|wanted|need a flat|requirement", re.I)
BROKER = re.compile(r"\bbroker(age)?\b|\bdealer\b|\bagent\b", re.I)
OWNER = re.compile(r"no broker|owner|direct", re.I)
PHONE = re.compile(r"(?<![\d/])(?:\+?91[\s-]?)?([6-9]\d{9})(?![\d/])")
BHK = re.compile(r"(\d)\s*(?:bhk|bkh|bedroom)", re.I)
RK = re.compile(r"(\d)\s*rk\b", re.I)
AREA = re.compile(r"(\d{3,4})\s*(?:sq\.?\s*ft|sqft|sq feet|square feet)", re.I)
RENT_RS = re.compile(r"(?:₹|rs\.?|inr)\s*([\d,]{3,9})", re.I)
RENT_KW = re.compile(r"\brent\b[^\d\n]{0,15}([\d,]{3,9})", re.I)
RENT_MONTH = re.compile(r"([\d,]{4,9})\s*(?:/-|per month|\bpm\b|p/m|month)", re.I)
RENT_K = re.compile(r"([\d.]+)\s*k\b", re.I)
DEPOSIT = re.compile(r"deposit[^\d]{0,15}([\d,]{3,9})", re.I)
LOCALITY = None  # replaced by places.extract (gazetteer + project patterns)
# classification: what is being offered, and to whom
RX_PG = re.compile(r"\bpg\b|paying guest|\bhostel\b|\bmess\b", re.I)
RX_FLATMATE = re.compile(r"flatmate|flat mate|roommate|room mate|\bsharing\b|co-?living", re.I)
RX_ROOM = re.compile(r"\broom\b|\brk\b", re.I)
RX_MALE = re.compile(r"\bboys?\b|\bmale\b|\bmen\b|gents", re.I)
RX_FEMALE = re.compile(r"\bgirls?\b|\bfemale\b|\bwomen\b|ladies", re.I)
RX_COUPLE = re.compile(r"couple", re.I)
RX_FAMILY = re.compile(r"\bfamil(y|ies)\b", re.I)
RX_UNFURNISHED = re.compile(r"unfurnish|non[- ]furnish|without furnitur", re.I)
RX_SEMI = re.compile(r"semi[- ]?furnish", re.I)
RX_FURNISHED = re.compile(r"furnish", re.I)


def classify(t: str) -> tuple[str, str, str]:
    """(listing_type, gender_pref, furnishing) from the post text. Order matters: pg wins over flatmate."""
    if RX_PG.search(t):
        kind = "pg"
    elif RX_FLATMATE.search(t):
        kind = "flatmate"
    elif RX_ROOM.search(t):
        kind = "room"
    else:
        kind = "flat"

    male, female = bool(RX_MALE.search(t)), bool(RX_FEMALE.search(t))
    if male and female:
        gender = "any"
    elif female:
        gender = "female"
    elif male:
        gender = "male"
    elif RX_COUPLE.search(t):
        gender = "couple"
    elif RX_FAMILY.search(t):
        gender = "family"
    else:
        gender = "unspecified"

    if RX_UNFURNISHED.search(t):
        furnishing = "unfurnished"
    elif RX_SEMI.search(t):
        furnishing = "semi"
    elif RX_FURNISHED.search(t):
        furnishing = "furnished"
    else:
        furnishing = "unspecified"

    return kind, gender, furnishing


def _num(s: str) -> int:
    return int(s.replace(",", "").strip())


def _plausible_rent(n: int) -> bool:
    return 3000 <= n <= 300000


def parse(text: str, city: str | None = None) -> dict:
    """Facts from a listing post. No network, no DB — pure so it can be checked."""
    t = " ".join(text.split())
    rent = None
    for rx in (RENT_RS, RENT_KW, RENT_MONTH):
        for m in rx.finditer(t):
            n = _num(m.group(1))
            if _plausible_rent(n):
                rent = n
                break
        if rent:
            break
    if rent is None:
        for m in RENT_K.finditer(t):
            n = int(float(m.group(1)) * 1000)
            if _plausible_rent(n):
                rent = n
                break

    bhk = None
    m = BHK.search(t) or RK.search(t)
    if m:
        suffix = "RK" if RK.fullmatch(m.group(0)) or "rk" in m.group(0).lower() else "BHK"
        bhk = f"{m.group(1)}{suffix}"

    phone = None
    m = PHONE.search(t)
    if m:
        phone = m.group(1)

    if WANTED.search(t):
        posted_by = "tenant"
    elif BROKER.search(t) and not OWNER.search(t):
        posted_by = "broker"
    elif OWNER.search(t):
        posted_by = "owner"
    else:
        posted_by = "unknown"

    dep = DEPOSIT.search(t)
    area = AREA.search(t)
    import places  # noqa: E402
    import brokerage  # noqa: E402
    import availability  # noqa: E402
    locality, project = places.extract(t, city)
    kind, gender, furnishing = classify(t)

    return {
        "rent": rent,
        "bhk": bhk,
        "phone": phone,
        "posted_by": posted_by,
        "deposit": _num(dep.group(1)) if dep else None,
        "area_sqft": int(area.group(1)) if area else None,
        "locality": locality,
        "project": project,
        "brokerage": brokerage.find_brokerage(t),
        "available_from": availability.find_availability(t),
        "listing_type": kind,
        "gender_pref": gender,
        "furnishing": furnishing,
    }


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def dedupe_key(url: str | None, phone: str | None, bhk: str | None, rent: int | None,
               locality: str | None = None, text: str = "") -> str:
    """url wins; then phone+bhk+rent bucket+locality, so reposts collapse but one agent's
    many flats stay separate. Text hash is the last resort when there is no phone/url."""
    if url:
        return "u:" + hashlib.sha1(url.encode()).hexdigest()[:32]
    if phone:
        tail = (locality or "").lower() or hashlib.sha1(_norm(text).encode()).hexdigest()[:8]
        return f"p:{phone}|{bhk or '-'}|{(rent or 0) // 2000}|{tail[:24]}"
    return "t:" + hashlib.sha1(_norm(text).encode()).hexdigest()[:32]


def selfcheck() -> None:
    a = parse("2 BHK Fully Furnished flat for rent in Whitefield, Bangalore. Rent 28,000. No brokerage. Call 9876543210")
    assert a["bhk"] == "2BHK", a
    assert a["rent"] == 28000, a
    assert a["phone"] == "9876543210", a
    assert a["posted_by"] == "owner", a
    assert a["locality"] == "Whitefield", a

    b = parse("FLAT REQUIRED ON RENT for family, 3bhk, budget 45k, Whitefield")
    assert b["posted_by"] == "tenant", b
    assert b["rent"] == 45000, b
    assert b["bhk"] == "3BHK", b

    c = parse("1 RK available Hinjewadi, Pune. Rs 9,500/month. Broker 9123456789")
    assert c["bhk"] == "1RK", c
    assert c["rent"] == 9500, c
    assert c["posted_by"] == "broker", c

    assert dedupe_key(None, "9876543210", "2BHK", 28000) == dedupe_key(None, "9876543210", "2BHK", 29999)
    assert dedupe_key(None, "9876543210", "2BHK", 28000) != dedupe_key(None, "9876543210", "2BHK", 32000)
    assert dedupe_key("https://x/1", None, None, None).startswith("u:")
    # no phone: same text dedupes, different text does not collide
    assert dedupe_key(None, None, None, None, text="2 BHK  Whitefield 25k") == dedupe_key(None, None, None, None, text="2 bhk whitefield 25k")
    assert dedupe_key(None, None, None, None, text="a") != dedupe_key(None, None, None, None, text="b")
    # one agent, one phone, two different flats at the same rent -> two rows
    assert dedupe_key(None, "8447447008", "1BHK", 13000, "Rajinder Nagar") != dedupe_key(None, "8447447008", "1BHK", 13000, "Karol Bagh")

    # classification
    f1 = parse("One female flatmate needed in 3 interconnected rooms, rent 7k, West Patel Nagar")
    assert (f1["listing_type"], f1["gender_pref"]) == ("flatmate", "female"), f1
    f2 = parse("PG for boys, 1 sharing seat in 1RK, rent 6000")
    assert (f2["listing_type"], f2["gender_pref"]) == ("pg", "male"), f2
    f3 = parse("2 BHK fully furnished flat for family in Whitefield, rent 28000")
    assert (f3["listing_type"], f3["gender_pref"], f3["furnishing"]) == ("flat", "family", "furnished"), f3
    f4 = parse("Semi furnished 1 BHK for boys and girls, rent 15000")
    assert (f4["gender_pref"], f4["furnishing"]) == ("any", "semi"), f4
    print("selfcheck ok")


def reclassify() -> None:
    """Re-derive type/gender/furnishing from stored raw_text — no Telegram round-trip."""
    from collections import Counter
    from sqlalchemy import select
    from database import SessionLocal
    from models import RentalListing

    with SessionLocal() as db:
        rows = db.scalars(select(RentalListing)).all()
        changed = 0
        for r in rows:
            k, g, f = classify(r.raw_text or "")
            if (r.listing_type, r.gender_pref, r.furnishing) != (k, g, f):
                r.listing_type, r.gender_pref, r.furnishing = k, g, f
                changed += 1
        db.commit()
        print(f"reclassified {changed}/{len(rows)}")
        print("type   ", dict(Counter(r.listing_type for r in rows)))
        print("gender ", dict(Counter(r.gender_pref for r in rows)))
        print("furnish", dict(Counter(r.furnishing for r in rows)))


async def ingest() -> None:
    from sqlalchemy import select
    from database import Base, SessionLocal, engine
    from models import RentalListing, utcnow
    import places  # noqa: E402
    from tg import _client, _env

    Base.metadata.create_all(bind=engine)
    stats = {"seen": 0, "wanted": 0, "noise": 0, "new": 0, "updated": 0, "with_phone": 0}
    batch: set[str] = set()

    async with _client(_env()) as c:
        with SessionLocal() as db:
            for city, ref in CHANNELS:
                try:
                    ent = await c.get_entity(ref)
                except Exception as e:
                    print(f"{city}: cannot resolve {ref}: {type(e).__name__}")
                    continue
                chan = getattr(ent, "username", None) or str(ref)
                got = 0
                async for m in c.iter_messages(ent, limit=LIMIT):
                    if not m.message or len(m.message) < 40:
                        continue
                    stats["seen"] += 1
                    got += 1
                    f = parse(m.message, city)
                    if f["posted_by"] == "tenant":
                        stats["wanted"] += 1
                        # store tenant requirement (demand capture)
                        from models import TenantRequirement
                        key = "treq:" + hashlib.sha1(
                            f"{f['phone']}|{city}|{f['bhk']}|{f['rent']}|{f['locality']}".encode()
                        ).hexdigest()[:32]
                        existing = db.scalar(select(TenantRequirement).where(TenantRequirement.dedupe_key == key))
                        if existing:
                            existing.last_seen = utcnow()
                            if m.date.replace(tzinfo=None) > (existing.posted_at or existing.first_seen):
                                existing.posted_at = m.date.replace(tzinfo=None)
                        else:
                            db.add(TenantRequirement(
                                source=f"telegram:{chan}",
                                source_ref=str(m.id),
                                city=city,
                                locality=f["locality"],
                                bhk=f["bhk"],
                                budget=f["rent"],
                                gender_pref=f["gender_pref"],
                                furnishing=f["furnishing"],
                                phone=f["phone"],
                                raw_text=m.message[:4000],
                                posted_at=m.date.replace(tzinfo=None),
                                dedupe_key=key,
                                status="active",
                            ))
                        db.commit()
                        continue
                    if f["rent"] is None and f["bhk"] is None:
                        stats["noise"] += 1  # not a listing: spam, chatter, "2 rs demo"
                        continue
                    if f["phone"]:
                        stats["with_phone"] += 1

                    url = None
                    for e in (m.entities or []):
                        u = getattr(e, "url", None)
                        if u and "http" in u:
                            url = u
                            break
                    key = dedupe_key(url, f["phone"], f["bhk"], f["rent"], f["locality"], m.message)
                    if key in batch:
                        stats["updated"] += 1
                        continue
                    row = db.scalar(select(RentalListing).where(RentalListing.dedupe_key == key))

                    media_kind = None
                    media_path = None
                    media_hash = None
                    # only fetch the photo when we have none: otherwise every scheduled run
                    # re-downloads every image in the window
                    if DOWNLOAD_MEDIA and (row is None or not row.media_path) and getattr(m, "photo", None):
                        try:
                            MEDIA_DIR.mkdir(parents=True, exist_ok=True)
                            city_dir = MEDIA_DIR / city
                            city_dir.mkdir(parents=True, exist_ok=True)
                            downloaded = await m.download_media(file=str(city_dir))
                            if downloaded:
                                data = Path(downloaded).read_bytes()
                                media_hash = hashlib.sha256(data).hexdigest()
                                media_kind = "photo"
                                media_path = str(Path(downloaded).relative_to(BASE_DIR))
                        except Exception as ex:
                            print(f"  media download failed msg {m.id}: {type(ex).__name__}")

                    if row:
                        row.last_seen = utcnow()
                        row.rent = f["rent"] or row.rent
                        # track reposts: a new message id means the property was posted again
                        if row.source_ref != str(m.id):
                            row.repost_count = (row.repost_count or 1) + 1
                            row.last_posted_at = m.date.replace(tzinfo=None)
                        if media_path and not row.media_path:
                            row.media_kind = media_kind
                            row.media_path = media_path
                            row.media_hash = media_hash
                        # backfill new fields on existing rows when missing
                        if not row.brokerage:
                            row.brokerage = f["brokerage"]
                        if not row.available_from:
                            row.available_from = f["available_from"]
                        if not row.posted_at:
                            row.posted_at = m.date.replace(tzinfo=None)
                        if not row.project:
                            row.project = f["project"]
                        if not row.locality:
                            row.locality = f["locality"]
                        stats["updated"] += 1
                    else:
                        db.add(RentalListing(
                            source=f"telegram:{chan}",
                            source_ref=str(m.id),
                            url=url,
                            dedupe_key=key,
                            city=city,
                            locality=f["locality"],
                            project=f["project"],
                            brokerage=f["brokerage"],
                            available_from=f["available_from"],
                            posted_at=m.date.replace(tzinfo=None),
                            last_posted_at=m.date.replace(tzinfo=None),
                            repost_count=1,
                            bhk=f["bhk"],
                            rent=f["rent"],
                            deposit=f["deposit"],
                            area_sqft=f["area_sqft"],
                            owner_phone=f["phone"],
                            posted_by=f["posted_by"],
                            listing_type=f["listing_type"],
                            gender_pref=f["gender_pref"],
                            furnishing=f["furnishing"],
                            media_kind=media_kind,
                            media_path=media_path,
                            media_hash=media_hash,
                            raw_text=m.message[:4000],
                            # public post != consent to be brokered; contact_ready only after a call
                            contact_ready=False,
                        ))
                        batch.add(key)
                        stats["new"] += 1
                db.commit()
                print(f"{city:<10} @{chan:<24} read {got:<4}")

    print(f"\nseen={stats['seen']} wanted={stats['wanted']} noise={stats['noise']} new={stats['new']} "
          f"updated={stats['updated']} with_phone={stats['with_phone']}")
    with SessionLocal() as db:
        for r in db.scalars(select(RentalListing).order_by(RentalListing.id.desc()).limit(8)):
            print(f"  [{r.city:<9}] {r.bhk or '?':<5} ₹{r.rent or 0:<7} {r.posted_by:<8} "
                  f"{(r.locality or '?')[:18]:<18} {r.owner_phone or '-'}")


if __name__ == "__main__":
    if "--selfcheck" in sys.argv:
        selfcheck()
    elif "--reclassify" in sys.argv:
        reclassify()
    else:
        asyncio.run(ingest())
