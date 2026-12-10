"""Rental listings API — read-only view of what the ingest stored."""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from database import get_db
from models import RentalListing, User
from services.auth import get_current_user

router = APIRouter()


def _out(r: RentalListing) -> dict:
    url = r.url
    if not url and r.source and r.source.startswith("telegram:") and r.source_ref:
        chan = r.source.split(":", 1)[1]
        if chan.startswith("-"):
            cid = chan.lstrip("-")
            if cid.startswith("100"):
                cid = cid[3:]
            url = f"https://t.me/c/{cid}/{r.source_ref}"
        else:
            url = f"https://t.me/{chan}/{r.source_ref}"
    return {
        "id": r.id,
        "source": r.source,
        "url": url,
        "city": r.city,
        "locality": r.locality,
        "project": r.project,
        "brokerage": r.brokerage,
        "available_from": r.available_from,
        "posted_at": r.posted_at.isoformat() if r.posted_at else None,
        "last_posted_at": r.last_posted_at.isoformat() if r.last_posted_at else None,
        "repost_count": r.repost_count or 1,
        "bhk": r.bhk,
        "rent": r.rent,
        "deposit": r.deposit,
        "area_sqft": r.area_sqft,
        "listing_type": r.listing_type,
        "gender_pref": r.gender_pref,
        "furnishing": r.furnishing,
        "has_media": bool(r.media_kind or r.media_path),
        "posted_by": r.posted_by,
        "status": r.status,
        "contact_ready": r.contact_ready,
        "owner_phone": r.owner_phone,
        "first_seen": r.first_seen,
        "last_seen": r.last_seen,
        "raw_text": (r.raw_text or "")[:600],
    }


@router.get("/stats")
def listing_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    city_rows = db.execute(
        select(
            RentalListing.city,
            func.count(),
            func.count(RentalListing.rent),
            func.count(RentalListing.owner_phone),
        ).group_by(RentalListing.city)
    ).all()

    def breakdown(col):
        return {
            k or "unspecified": n
            for k, n in db.execute(select(col, func.count()).group_by(col)).all()
        }

    return {
        "total": db.scalar(select(func.count()).select_from(RentalListing)),
        "cities": [
            {"city": c, "listings": n, "with_rent": r, "with_phone": p}
            for c, n, r, p in city_rows
        ],
        "types": breakdown(RentalListing.listing_type),
        "genders": breakdown(RentalListing.gender_pref),
    }


@router.get("/places")
def listing_places(
    city: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Areas and buildings, counted. `locality=none` / `project=none` find the unmentioned ones."""
    def group(col):
        stmt = select(col, func.count()).where(col.isnot(None))
        if city:
            stmt = stmt.where(RentalListing.city == city)
        rows = db.execute(stmt.group_by(col).order_by(func.count().desc())).all()
        return [{"name": k, "count": n} for k, n in rows]

    def missing(col):
        stmt = select(func.count()).select_from(RentalListing).where(col.is_(None))
        if city:
            stmt = stmt.where(RentalListing.city == city)
        return db.scalar(stmt)

    return {
        "areas": group(RentalListing.locality),
        "projects": group(RentalListing.project),
        "not_mentioned": {
            "area": missing(RentalListing.locality),
            "project": missing(RentalListing.project),
        },
    }


@router.get("")
def list_listings(
    city: Optional[str] = None,
    bhk: Optional[str] = None,
    listing_type: Optional[str] = Query(None, alias="type"),
    gender: Optional[str] = None,
    posted_by: Optional[str] = None,
    locality: Optional[str] = None,
    project: Optional[str] = None,
    brokerage: Optional[str] = None,
    min_rent: Optional[int] = None,
    max_rent: Optional[int] = None,
    has_media: Optional[bool] = None,
    exposed: Optional[str] = Query(None, description="none|recent|stale"),
    sort: Optional[str] = Query("fresh", description="fresh|newest|oldest|rent_asc|rent_desc|reposts"),
    q: Optional[str] = None,
    skip: int = 0,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(RentalListing)
    if city:
        stmt = stmt.where(RentalListing.city == city)
    if bhk:
        stmt = stmt.where(RentalListing.bhk == bhk)
    if listing_type:
        stmt = stmt.where(RentalListing.listing_type == listing_type)
    if gender:
        stmt = stmt.where(RentalListing.gender_pref == gender)
    if posted_by:
        stmt = stmt.where(RentalListing.posted_by == posted_by)
    if locality:
        stmt = stmt.where(RentalListing.locality.is_(None) if locality == "none"
                          else RentalListing.locality == locality)
    if project:
        stmt = stmt.where(RentalListing.project.is_(None) if project == "none"
                          else RentalListing.project == project)
    if brokerage:
        stmt = stmt.where(RentalListing.brokerage.is_(None) if brokerage == "none"
                          else RentalListing.brokerage == brokerage)
    if has_media is not None:
        cond = RentalListing.media_kind.isnot(None) | RentalListing.media_path.isnot(None)
        stmt = stmt.where(cond if has_media else ~cond)

    if exposed == "none":
        stmt = stmt.where(RentalListing.last_exposed_at.is_(None))
    elif exposed == "recent":
        from datetime import datetime, timedelta
        stmt = stmt.where(RentalListing.last_exposed_at >= datetime.utcnow() - timedelta(days=7))
    elif exposed == "stale":
        from datetime import datetime, timedelta
        stmt = stmt.where((RentalListing.last_exposed_at.is_(None)) |
                          (RentalListing.last_exposed_at < datetime.utcnow() - timedelta(days=7)))

    if sort == "newest":
        stmt = stmt.order_by(RentalListing.id.desc())
    elif sort == "oldest":
        stmt = stmt.order_by(RentalListing.id.asc())
    elif sort == "rent_asc":
        stmt = stmt.order_by(RentalListing.rent.asc().nullslast())
    elif sort == "rent_desc":
        stmt = stmt.order_by(RentalListing.rent.desc().nullslast())
    elif sort == "reposts":
        stmt = stmt.order_by(RentalListing.repost_count.desc().nullslast(), RentalListing.last_posted_at.desc().nullslast())
    else:
        stmt = stmt.order_by(RentalListing.last_posted_at.desc().nullslast(),
                             RentalListing.posted_at.desc().nullslast(),
                             RentalListing.id.desc())
    if min_rent is not None:
        stmt = stmt.where(RentalListing.rent >= min_rent)
    if max_rent is not None:
        stmt = stmt.where(RentalListing.rent <= max_rent)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(RentalListing.locality.ilike(like),
                              RentalListing.project.ilike(like),
                              RentalListing.raw_text.ilike(like)))

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.offset(skip).limit(limit)).all()
    return {"total": total, "items": [_out(r) for r in rows]}
