"""AI analysis endpoints — activity categorization and next-action suggestions."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from services.auth import get_current_user
from services.ai import categorize_activity, suggest_next_action
from models import Lead, Activity, User

router = APIRouter()


class AnalyzeActivityRequest(BaseModel):
    title: str
    description: str = ""


class SuggestActionRequest(BaseModel):
    lead_id: int


@router.post("/analyze")
def analyze_activity(body: AnalyzeActivityRequest, current_user: User = Depends(get_current_user)):
    """Categorize an activity and suggest a next action."""
    return categorize_activity(body.title, body.description)


@router.post("/suggest")
def suggest_action(body: SuggestActionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Suggest next action for a lead."""
    lead = db.get(Lead, body.lead_id)
    if not lead:
        return {"action": "Lead not found", "reason": ""}
    recent = (
        db.query(Activity)
        .filter(Activity.lead_id == lead.id)
        .order_by(Activity.created_at.desc())
        .first()
    )
    lead_info = {
        "name": lead.name,
        "status": lead.status.value if lead.status else None,
        "score": lead.score,
        "source": lead.source,
        "recent_activity": recent.title if recent else None,
    }
    return suggest_next_action(lead_info)
