"""Tenant requirements (demand) API."""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from database import get_db
from models import TenantRequirement, User
from services.auth import get_current_user

router = APIRouter()


def _out(r: TenantRequirement) -> dict:
    return {
        "id": r.id,
        "source": r.source,
        "city": r.city,
        "locality": r.locality or "Not mentioned",
        "bhk": r.bhk,
        "budget": r.budget,
        "gender_pref": r.gender_pref,
        "furnishing": r.furnishing,
        "phone": r.phone,
        "status": r.status,
        "posted_at": r.posted_at.isoformat() if r.posted_at else None,
        "first_seen": r.first_seen.isoformat() if r.first_seen else None,
        "raw_text": (r.raw_text or "")[:400],
    }


@router.get("/stats")
def tr_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.execute(
        select(TenantRequirement.city, func.count()).group_by(TenantRequirement.city)
    ).all()
    return {"total": db.scalar(select(func.count()).select_from(TenantRequirement)),
            "cities": [{"city": c, "count": n} for c, n in rows]}


@router.get("")
def list_tr(
    city: Optional[str] = None,
    bhk: Optional[str] = None,
    gender: Optional[str] = None,
    status: Optional[str] = Query("active", description="active|expired|fulfilled|all"),
    min_budget: Optional[int] = None,
    max_budget: Optional[int] = None,
    q: Optional[str] = None,
    skip: int = 0,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(TenantRequirement)
    if status and status != "all":
        stmt = stmt.where(TenantRequirement.status == status)
    if city:
        stmt = stmt.where(TenantRequirement.city == city)
    if bhk:
        stmt = stmt.where(TenantRequirement.bhk == bhk)
    if gender:
        stmt = stmt.where(TenantRequirement.gender_pref == gender)
    if min_budget is not None:
        stmt = stmt.where(TenantRequirement.budget >= min_budget)
    if max_budget is not None:
        stmt = stmt.where(TenantRequirement.budget <= max_budget)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(TenantRequirement.locality.ilike(like),
                              TenantRequirement.raw_text.ilike(like)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(TenantRequirement.posted_at.desc().nullslast(),
                                    TenantRequirement.id.desc()).offset(skip).limit(limit)).all()
    return {"total": total, "items": [_out(r) for r in rows]}
