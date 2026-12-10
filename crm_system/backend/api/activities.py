"""Activities API endpoints — global view across leads and customers."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from services.auth import get_current_user
from models import Activity, User

router = APIRouter()


class ActivityUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    end_time: Optional[str] = None  # ISO datetime


@router.get("")
def list_activities(
    lead_id: Optional[int] = None,
    customer_id: Optional[int] = None,
    activity_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Activity)
    if lead_id:
        q = q.filter(Activity.lead_id == lead_id)
    if customer_id:
        q = q.filter(Activity.customer_id == customer_id)
    if activity_type:
        q = q.filter(Activity.activity_type == activity_type)
    activities = q.order_by(Activity.created_at.desc()).offset(skip).limit(limit).all()
    return [_dict(a) for a in activities]


@router.get("/{activity_id}")
def get_activity(activity_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    act = db.get(Activity, activity_id)
    if not act:
        raise HTTPException(404, "Activity not found")
    return _dict(act)


@router.put("/{activity_id}")
def update_activity(activity_id: int, body: ActivityUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    act = db.get(Activity, activity_id)
    if not act:
        raise HTTPException(404, "Activity not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(act, k, v)
    db.commit()
    db.refresh(act)
    return _dict(act)


@router.delete("/{activity_id}", status_code=204)
def delete_activity(activity_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    act = db.get(Activity, activity_id)
    if not act:
        raise HTTPException(404, "Activity not found")
    db.delete(act)
    db.commit()


def _dict(a: Activity) -> dict:
    return {
        "id": a.id,
        "lead_id": a.lead_id,
        "customer_id": a.customer_id,
        "activity_type": a.activity_type.value if a.activity_type else None,
        "title": a.title,
        "description": a.description,
        "user_id": a.user_id,
        "start_time": a.start_time.isoformat() if a.start_time else None,
        "end_time": a.end_time.isoformat() if a.end_time else None,
        "duration": a.duration,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }
