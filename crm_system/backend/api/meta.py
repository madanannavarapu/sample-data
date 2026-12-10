"""Meta Business API endpoints — read-only by default, write operations require approval."""
import os
import json
from fastapi import APIRouter, Depends, Request, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from database import get_db
from services.auth import get_current_user
from services.meta_client import MetaClient
from models import User

router = APIRouter()


def get_meta_client() -> MetaClient:
    return MetaClient()


# ── Status & Diagnostics ─────────────────────────────────────────

@router.get("/status")
def meta_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Check Meta integration status: token validity, permissions, configured assets."""
    client = get_meta_client()
    token_info = client.validate_token()
    debug = client.debug_token() if token_info.get("valid") else None
    return {
        "configured": bool(client.access_token),
        "token_valid": token_info.get("valid", False),
        "token_info": token_info,
        "debug_token": debug,
        "assets": {
            "page_id": client.page_id or "not configured",
            "ig_id": client.ig_id or "not configured",
            "wa_phone_number_id": client.wa_phone_number_id or "not configured",
            "ad_account_id": client.ad_account_id or "not configured",
        },
    }


# ── Facebook Page ────────────────────────────────────────────────

@router.get("/page")
def get_page(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get Facebook Page info and recent posts."""
    client = get_meta_client()
    info = client.get_page_info()
    posts = client.get_page_posts(limit=5)
    client.log_action(db, "get_page", "page", "success" if "error" not in info else "error", str(info.get("name", "")))
    return {"page": info, "recent_posts": posts}


@router.post("/page/post")
def create_page_post(
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a Facebook Page post. Requires approved=True in body."""
    message = body.get("message", "")
    approved = body.get("approved", False)
    if not message:
        raise HTTPException(status_code=400, detail="Message is required")
    client = get_meta_client()
    result = client.create_page_post(message, approved=approved)
    status = "success" if "error" not in result else "error"
    client.log_action(db, "create_page_post", "page/feed", status, message[:100])
    return result


# ── Instagram ────────────────────────────────────────────────────

@router.get("/instagram")
def get_instagram(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get Instagram Business account info and recent media."""
    client = get_meta_client()
    info = client.get_instagram_info()
    media = client.get_instagram_media(limit=5)
    client.log_action(db, "get_instagram", "instagram", "success" if "error" not in info else "error", str(info.get("username", "")))
    return {"account": info, "recent_media": media}


@router.post("/instagram/post")
def create_instagram_post(
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create an Instagram post. Requires approved=True in body."""
    image_url = body.get("image_url", "")
    caption = body.get("caption", "")
    approved = body.get("approved", False)
    if not image_url or not caption:
        raise HTTPException(status_code=400, detail="image_url and caption are required")
    client = get_meta_client()
    result = client.create_instagram_post(image_url, caption, approved=approved)
    status = "success" if "error" not in result else "error"
    client.log_action(db, "create_instagram_post", "instagram/media", status, caption[:100])
    return result


# ── Facebook Page Video ──────────────────────────────────────────

@router.post("/page/video")
def create_page_video(
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a video to the Facebook Page. Requires approved=True in body."""
    video_path = body.get("video_path", "")
    description = body.get("description", "")
    approved = body.get("approved", False)
    if not video_path:
        raise HTTPException(status_code=400, detail="video_path is required")
    client = get_meta_client()
    result = client.create_page_video(video_path, description=description, approved=approved)
    status = "success" if "error" not in result else "error"
    client.log_action(db, "create_page_video", "page/videos", status, description[:100])
    return result


# ── Instagram Reel ───────────────────────────────────────────────

@router.post("/instagram/reel")
def create_instagram_reel(
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create an Instagram Reel. Requires video_url (publicly accessible) and caption. Requires approved=True."""
    video_url = body.get("video_url", "")
    caption = body.get("caption", "")
    approved = body.get("approved", False)
    if not video_url or not caption:
        raise HTTPException(status_code=400, detail="video_url and caption are required")
    client = get_meta_client()
    result = client.create_instagram_reel(video_url, caption, approved=approved)
    status = "success" if "error" not in result else "error"
    client.log_action(db, "create_instagram_reel", "instagram/media", status, caption[:100])
    return result

@router.get("/whatsapp")
def get_whatsapp(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get WhatsApp Business account info."""
    client = get_meta_client()
    info = client.get_whatsapp_info()
    client.log_action(db, "get_whatsapp", "whatsapp", "success" if "error" not in info else "error")
    return info


@router.post("/whatsapp/send")
def send_whatsapp(
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a WhatsApp message. Requires approved=True in body."""
    to = body.get("to", "")
    message = body.get("message", "")
    approved = body.get("approved", False)
    if not to or not message:
        raise HTTPException(status_code=400, detail="to and message are required")
    client = get_meta_client()
    result = client.send_whatsapp_message(to, message, approved=approved)
    status = "success" if "error" not in result else "error"
    client.log_action(db, "send_whatsapp", "whatsapp/messages", status, f"to={to}")
    return result


# ── Webhook (Meta verification + inbound messages) ───────────────

@router.get("/webhook")
def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """Meta webhook verification endpoint."""
    verify_token = os.getenv("META_WA_VERIFY_TOKEN", "")
    challenge = MetaClient.verify_webhook(hub_mode, hub_verify_token, hub_challenge, verify_token)
    if challenge:
        return int(challenge)
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def receive_webhook(request: Request, db: Session = Depends(get_db)):
    """Receive inbound WhatsApp messages and events."""
    try:
        body = await request.json()
    except Exception:
        return {"status": "ok"}

    # Process WhatsApp messages
    for entry in body.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            messages = value.get("messages", [])
            for msg in messages:
                from_number = msg.get("from", "")
                text = msg.get("text", {}).get("body", "")
                msg_type = msg.get("type", "")
                timestamp = msg.get("timestamp", "")

                # Log inbound message
                client = get_meta_client()
                client.log_action(
                    db,
                    "inbound_whatsapp",
                    "webhook",
                    "success",
                    f"from={from_number} type={msg_type} text={text[:100]}",
                )

                # TODO: Match phone to listing owner or tenant lead
                # TODO: Update contact_ready if owner confirms availability
                # TODO: Send auto-reply if configured

    return {"status": "ok"}