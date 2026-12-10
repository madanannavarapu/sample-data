"""Dashboard stats endpoint."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from services.auth import get_current_user
from models import Lead, Customer, Activity, LeadStatus, User

router = APIRouter()


@router.get("/stats")
def dashboard_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    total_leads = db.query(Lead).count()
    total_customers = db.query(Customer).count()

    status_counts = (
        db.query(Lead.status, func.count(Lead.id))
        .group_by(Lead.status)
        .all()
    )
    leads_by_status = {s.value: c for s, c in status_counts}

    won = leads_by_status.get(LeadStatus.won.value, 0)
    lost = leads_by_status.get(LeadStatus.lost.value, 0)
    active = total_leads - won - lost
    conversion_rate = round(won / (total_leads - lost) * 100, 1) if (total_leads - lost) > 0 else 0.0

    recent = (
        db.query(Activity)
        .order_by(Activity.created_at.desc())
        .limit(5)
        .all()
    )
    recent_activities = [
        {
            "id": a.id,
            "activity_type": a.activity_type.value if a.activity_type else None,
            "title": a.title,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in recent
    ]

    return {
        "total_leads": total_leads,
        "total_customers": total_customers,
        "leads_by_status": leads_by_status,
        "active_leads": active,
        "won_leads": won,
        "lost_leads": lost,
        "conversion_rate": conversion_rate,
        "recent_activities": recent_activities,
    }
