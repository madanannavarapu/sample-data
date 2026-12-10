"""Inbound email classification, templates, and sending."""

import os
import logging

logger = logging.getLogger(__name__)

# ponytail: keyword classifier, upgrade to LLM when finance/non-finance boundary gets fuzzy
_FINANCE_KEYWORDS = [
    "payment", "invoice", "bill", "amount", "refund", "subscription",
    "pricing", "cost", "charge", "receipt", "paid", "transaction",
    "fee", "due", "renewal", "quote", "estimate", "billing", "payable",
    "owe", "debit", "credit", "account balance", "outstanding",
    "price", "money", "deposit",
]

# Quick-reply templates — dropdown inserts body_text + sets template_name
TEMPLATES = {
    "acknowledgement": (
        "Thanks for reaching out. We've received your request and "
        "our team will get back to you shortly."
    ),
    "pricing": (
        "Thanks for your interest. Here's our pricing overview:\n\n"
        "[Pricing details to be filled]\n\n"
        "Let us know if you have any questions."
    ),
    "demo": (
        "We'd be happy to schedule a demo. Please let us know "
        "what time works best for you and we'll confirm promptly."
    ),
    "support": (
        "Thanks for contacting support. We've logged your issue "
        "and will follow up with an update shortly."
    ),
}


def classify_email(subject: str, body: str) -> str:
    """Returns 'finance' or 'other' based on keyword matching."""
    text = f"{subject} {body}".lower()
    for kw in _FINANCE_KEYWORDS:
        if kw in text:
            return "finance"
    return "other"


def build_suggested_reply(original_subject: str) -> str:
    """Default suggested reply body for a new draft."""
    return (
        f"Thank you for your message regarding '{original_subject}'.\n\n"
        "We've received your inquiry and a team member will review it shortly.\n\n"
        "Best regards,\nCRM Team"
    )


def is_unchanged_from_template(body: str) -> str | None:
    """Returns the template name if body matches a template exactly, else None."""
    for name, template_body in TEMPLATES.items():
        if body and body.strip() == template_body.strip():
            return name
    return None


def send_email(to_email: str, subject: str, body: str) -> bool:
    """Send email via Resend. Returns True on success."""
    api_key = os.getenv("RESEND_API_KEY", "")
    if not api_key:
        logger.warning("RESEND_API_KEY not set — skipping send to %s", to_email)
        return False
    try:
        import resend
        resend.api_key = api_key
        from_addr = os.getenv("RESEND_FROM", "onboarding@resend.dev")
        resend.Emails.send({
            "from": from_addr,
            "to": [to_email],
            "subject": subject,
            "text": body,
        })
        logger.info("Email sent to %s — %s", to_email, subject)
        return True
    except Exception as e:
        logger.error("Failed to send email to %s: %s", to_email, e)
        return False
