"""Email inbound webhook and send endpoints."""
import logging
from fastapi import APIRouter, Request
from services.email_inbound import classify_email

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/inbound")
async def inbound_webhook(request: Request):
    """Resend inbound email webhook.

    Resend sends POST with {"type":"email.received","data":{...}}
    when an email is received on a managed inbound domain.
    """
    try:
        event = await request.json()
    except Exception:
        return {"ok": False, "error": "invalid JSON"}

    if event.get("type") != "email.received":
        return {"ok": True}  # acknowledge non-email events silently

    data = event.get("data", {})
    subject = data.get("subject", "")
    from_addr = data.get("from", "")
    # Resend delivers plain-text body in 'body_plain' or we extract from other fields
    body = data.get("body_plain") or data.get("body_html") or ""

    category = classify_email(subject, body)

    logger.info(
        "Inbound email from=%s subject=%s category=%s",
        from_addr, subject, category,
    )

    return {
        "ok": True,
        "email_id": data.get("email_id"),
        "category": category,
    }
