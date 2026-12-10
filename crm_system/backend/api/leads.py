"""Leads API endpoints."""
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from services.auth import get_current_user
from database import get_db
from models import Lead, LeadComment, Customer, Activity, ActivityType, LeadStatus, User

router = APIRouter()


# --- Schemas ---

class LeadCreate(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    source: Optional[str] = None
    notes: Optional[str] = None
    org_id: int = 1


class LeadUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    source: Optional[str] = None
    status: Optional[str] = None
    score: Optional[int] = None
    notes: Optional[str] = None


class CommentCreate(BaseModel):
    body: str
    author: str = "user"


class ActivityCreate(BaseModel):
    activity_type: str
    title: str
    description: Optional[str] = None
    user_id: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


# --- Endpoints ---

@router.get("")
def list_leads(
    status: Optional[str] = None,
    source: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Lead)
    if status:
        q = q.filter(Lead.status == status)
    if source:
        q = q.filter(Lead.source == source)
    if search:
        q = q.filter(Lead.name.ilike(f"%{search}%"))
    leads = q.order_by(Lead.created_at.desc()).offset(skip).limit(limit).all()
    return [_lead_dict(l) for l in leads]


@router.post("", status_code=201)
def create_lead(body: LeadCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lead = Lead(**body.model_dump(exclude={"org_id"}), org_id=current_user.org_id)
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return _lead_dict(lead)


@router.get("/{lead_id}")
def get_lead(lead_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    return _lead_dict(lead)


@router.put("/{lead_id}")
def update_lead(lead_id: int, body: LeadUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(lead, k, v)
    lead.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(lead)
    return _lead_dict(lead)


@router.delete("/{lead_id}", status_code=204)
def delete_lead(lead_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    db.delete(lead)
    db.commit()


# --- Convert ---

@router.post("/{lead_id}/convert")
def convert_lead(lead_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    if lead.status == LeadStatus.won:
        raise HTTPException(400, "Lead already converted")

    customer = Customer(
        lead_id=lead.id,
        name=lead.name,
        email=lead.email,
        phone=lead.phone,
        company_name=lead.company,
        org_id=lead.org_id,
    )
    db.add(customer)

    activity = Activity(
        lead_id=lead.id,
        activity_type=ActivityType.status_change,
        title="Lead converted to customer",
        description=f"{lead.name} converted",
        org_id=lead.org_id,
        user_id=current_user.id,
    )
    db.add(activity)

    lead.status = LeadStatus.won
    db.commit()
    db.refresh(customer)
    return {"customer_id": customer.id, "lead_id": lead.id}


# --- Lead Activities ---

@router.get("/{lead_id}/activities")
def get_lead_activities(lead_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    activities = (
        db.query(Activity)
        .filter(Activity.lead_id == lead_id)
        .order_by(Activity.created_at.desc())
        .all()
    )
    return [_activity_dict(a) for a in activities]


@router.post("/{lead_id}/activities", status_code=201)
def add_lead_activity(lead_id: int, body: ActivityCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    activity = Activity(lead_id=lead_id, org_id=lead.org_id, user_id=current_user.id, created_by=current_user.username, **body.model_dump(exclude={"user_id"}))
    db.add(activity)
    db.commit()
    db.refresh(activity)

    from services.rule_engine import evaluate_and_execute
    context = {
        "lead": {
            "id": lead.id, "name": lead.name, "status": lead.status.value,
            "score": lead.score, "source": lead.source, "company": lead.company,
        },
        "activity": {
            "type": activity.activity_type.value if activity.activity_type else None,
            "title": activity.title, "description": activity.description,
        },
    }
    evaluate_and_execute(db, "lead", lead.id, context)

    return _activity_dict(activity)


@router.get("/{lead_id}/comments")
def get_lead_comments(lead_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    comments = (
        db.query(LeadComment)
        .filter(LeadComment.lead_id == lead_id)
        .order_by(LeadComment.created_at.desc())
        .all()
    )
    return [{"id": c.id, "body": c.body, "author": c.author, "created_at": c.created_at.isoformat()} for c in comments]


@router.post("/{lead_id}/comments", status_code=201)
def add_lead_comment(lead_id: int, body: CommentCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    comment = LeadComment(lead_id=lead_id, author=current_user.username, **body.model_dump(exclude={"author"}))
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return {"id": comment.id, "body": comment.body, "author": comment.author, "created_at": comment.created_at.isoformat()}


# --- Helpers ---

def _lead_dict(l: Lead) -> dict:
    return {
        "id": l.id,
        "name": l.name,
        "email": l.email,
        "phone": l.phone,
        "company": l.company,
        "source": l.source,
        "status": l.status.value if l.status else None,
        "score": l.score,
        "notes": l.notes,
        "org_id": l.org_id,
        "created_at": l.created_at.isoformat() if l.created_at else None,
        "updated_at": l.updated_at.isoformat() if l.updated_at else None,
    }


def _activity_dict(a: Activity) -> dict:
    return {
        "id": a.id,
        "activity_type": a.activity_type.value if a.activity_type else None,
        "title": a.title,
        "description": a.description,
        "user_id": a.user_id,
        "start_time": a.start_time.isoformat() if a.start_time else None,
        "end_time": a.end_time.isoformat() if a.end_time else None,
        "duration": a.duration,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }
