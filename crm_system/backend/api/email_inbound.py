"""Inbound email webhook + draft management."""

import logging
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from models import EmailDraft, Activity, ActivityType, Lead, Customer, User
from services.auth import get_current_user
from services.email_inbound import (
    classify_email, build_suggested_reply, send_email, TEMPLATES,
    is_unchanged_from_template,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────────

class InboundEmailPayload(BaseModel):
    """Resend inbound webhook payload (JSON mode)."""
    from_email: str
    to: list[str]
    subject: str = ""
    text: str = ""
    html: str = ""
    # ponytail: only handling common fields, add attachments/headers when needed


class DraftUpdate(BaseModel):
    classification: Optional[str] = None
    body_text: Optional[str] = None
    template_name: Optional[str] = None


class DraftOut(BaseModel):
    id: int
    from_email: str
    to_email: str
    subject: str
    body_text: Optional[str] = None
    classification: str
    status: str
    template_name: Optional[str] = None
    created_at: str


# ── Helpers ──────────────────────────────────────────────────────────

def _parse_sender(raw: str) -> str:
    """Extract email address from 'Name <email>' format."""
    if "<" in raw and ">" in raw:
        return raw.split("<")[1].split(">")[0].strip()
    return raw.strip()


def _match_contact(email: str, db: Session) -> dict:
    """Try to find a Lead or Customer by email. Returns {type, id, name} or empty."""
    lead = db.query(Lead).filter(Lead.email == email).first()
    if lead:
        return {"type": "lead", "id": lead.id, "name": lead.name}
    cust = db.query(Customer).filter(Customer.email == email).first()
    if cust:
        return {"type": "customer", "id": cust.id, "name": cust.name}
    return {}


def _log_activity(db: Session, contact: dict, title: str, description: str):
    """Create an Activity record for the inbound email."""
    kwargs = {"org_id": 1, "activity_type": ActivityType.email, "title": title,
              "description": description, "created_by": "email_bot"}
    if contact.get("type") == "lead":
        kwargs["lead_id"] = contact["id"]
    elif contact.get("type") == "customer":
        kwargs["customer_id"] = contact["id"]
    db.add(Activity(**kwargs))
    db.commit()


# ── Webhook (no auth — called by Resend) ─────────────────────────────

@router.post("/inbound", status_code=200)
def inbound_webhook(payload: InboundEmailPayload, db: Session = Depends(get_db)):
    """Receive inbound email from Resend. All emails → draft for approval."""
    sender = _parse_sender(payload.from_email)
    subject = payload.subject or "(no subject)"
    body = payload.text or payload.html or ""

    contact = _match_contact(sender, db)
    classification = classify_email(subject, body)
    reply = build_suggested_reply(subject)

    draft = EmailDraft(
        from_email=sender, to_email=",".join(payload.to),
        subject=subject, body_text=reply,
        classification=classification, status="pending",
        original_inbound={"subject": subject, "body": body, "sender": sender},
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)

    _log_activity(db, contact, f"Inbound: {subject}",
                  f"From {sender}. Draft #{draft.id} created, awaiting approval.")

    return {"status": "drafted", "draft_id": draft.id, "classification": classification}


# ── Draft management (auth required) ─────────────────────────────────

@router.get("/drafts")
def list_drafts(status: str = "pending", db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    drafts = db.query(EmailDraft).filter(EmailDraft.status == status)\
               .order_by(EmailDraft.created_at.desc()).all()
    return [DraftOut(
        id=d.id, from_email=d.from_email, to_email=d.to_email,
        subject=d.subject, body_text=d.body_text,
        classification=d.classification, status=d.status,
        template_name=d.template_name,
        created_at=d.created_at.isoformat() if d.created_at else "",
    ) for d in drafts]


@router.patch("/drafts/{draft_id}")
def update_draft(draft_id: int, body: DraftUpdate, db: Session = Depends(get_db),
                 _: User = Depends(get_current_user)):
    """Override classification, body, or template from the review UI."""
    draft = db.get(EmailDraft, draft_id)
    if not draft:
        raise HTTPException(404, "Draft not found")
    if draft.status != "pending":
        raise HTTPException(400, f"Cannot edit draft in status '{draft.status}'")

    if body.classification is not None:
        draft.classification = body.classification
    if body.body_text is not None:
        draft.body_text = body.body_text
    if body.template_name is not None:
        if body.template_name not in TEMPLATES and body.template_name != "":
            raise HTTPException(400, f"Unknown template '{body.template_name}'")
        draft.template_name = body.template_name or None
    db.commit()
    db.refresh(draft)
    return {"status": "updated", "draft_id": draft.id}


@router.post("/drafts/{draft_id}/approve")
def approve_draft(draft_id: int, db: Session = Depends(get_db),
                  current_user: User = Depends(get_current_user)):
    draft = db.get(EmailDraft, draft_id)
    if not draft:
        raise HTTPException(404, "Draft not found")
    if draft.status != "pending":
        raise HTTPException(400, f"Draft already {draft.status}")

    # Guardrail: block if body is unchanged from a quick-reply template
    matched = is_unchanged_from_template(draft.body_text)
    if matched:
        raise HTTPException(400,
            f"Draft body is identical to the '{matched}' template. "
            f"Personalize it before sending, or use PATCH /api/email/drafts/{draft_id} to edit."
        )

    body_to_send = draft.edited_body or draft.body_text or ""
    sent = send_email(draft.from_email, f"Re: {draft.subject}", body_to_send)
    if not sent:
        raise HTTPException(502, "Failed to send email")

    draft.status = "sent"
    draft.approved_by = current_user.id
    draft.sent_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "sent", "draft_id": draft.id}


@router.post("/drafts/{draft_id}/reject")
def reject_draft(draft_id: int, db: Session = Depends(get_db),
                 _: User = Depends(get_current_user)):
    draft = db.get(EmailDraft, draft_id)
    if not draft:
        raise HTTPException(404, "Draft not found")
    if draft.status != "pending":
        raise HTTPException(400, f"Draft already {draft.status}")
    draft.status = "rejected"
    db.commit()
    return {"status": "rejected", "draft_id": draft.id}
