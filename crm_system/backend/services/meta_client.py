"""Meta Graph API + WhatsApp Cloud API client for Rent Wisely CRM.

Read-only by default. Write operations (publish, send) require explicit approval.
All API calls are logged to MetaAuditLog for audit trail.
"""
import os
import time
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

import requests
from sqlalchemy.orm import Session

logger = logging.getLogger("meta_client")

GRAPH_API_VERSION = "v21.0"
GRAPH_API_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


class MetaClient:
    """Client for Meta Graph API, Instagram Graph API, and WhatsApp Cloud API."""

    def __init__(self, access_token: str = None, app_secret: str = None):
        self.access_token = access_token or os.getenv("META_ACCESS_TOKEN", "")
        self.app_secret = app_secret or os.getenv("META_APP_SECRET", "")
        self.page_id = os.getenv("META_PAGE_ID", "")
        self.ig_id = os.getenv("META_IG_ID", "")
        self.wa_phone_number_id = os.getenv("META_WA_PHONE_NUMBER_ID", "")
        self.ad_account_id = os.getenv("META_AD_ACCOUNT_ID", "")

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict = None,
        json_data: dict = None,
        retries: int = 3,
    ) -> dict:
        """Make a request to the Graph API with retry on rate limits."""
        url = f"{GRAPH_API_BASE}/{endpoint}"
        for attempt in range(retries):
            try:
                resp = requests.request(
                    method,
                    url,
                    headers=self._headers(),
                    params=params,
                    json=json_data,
                    timeout=30,
                )
                if resp.status_code == 429:
                    # Rate limited — wait and retry
                    wait = 2 ** attempt
                    logger.warning(f"Rate limited on {endpoint}, waiting {wait}s")
                    time.sleep(wait)
                    continue
                if resp.status_code >= 400:
                    error = resp.json().get("error", {})
                    logger.error(f"Meta API error on {endpoint}: {error.get('message', resp.text)}")
                    return {"error": error.get("message", resp.text), "code": error.get("code")}
                return resp.json()
            except requests.RequestException as e:
                logger.error(f"Request failed on {endpoint}: {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return {"error": str(e)}
        return {"error": "Max retries exceeded"}

    # ── Token & App Diagnostics ──────────────────────────────────

    def validate_token(self) -> dict:
        """Check if the access token is valid and what permissions it has."""
        if not self.access_token:
            return {"valid": False, "error": "No access token configured"}
        result = self._request("GET", "me", params={"fields": "id,name"})
        if "error" in result:
            return {"valid": False, "error": result["error"]}
        # Get permissions
        perms = self._request("GET", "me/permissions")
        granted = []
        if "data" in perms:
            granted = [p["permission"] for p in perms["data"] if p.get("status") == "granted"]
        return {
            "valid": True,
            "user_id": result.get("id"),
            "name": result.get("name"),
            "permissions": granted,
            "page_id": self.page_id,
            "ig_id": self.ig_id,
            "wa_phone_number_id": self.wa_phone_number_id,
        }

    def debug_token(self) -> dict:
        """Get detailed token info including expiry and scopes."""
        if not self.app_secret or not self.access_token:
            return {"error": "App secret or access token not configured"}
        result = self._request(
            "GET",
            "debug_token",
            params={"input_token": self.access_token, "access_token": f"{os.getenv('META_APP_ID', '')}|{self.app_secret}"},
        )
        return result

    # ── Facebook Page ────────────────────────────────────────────

    def get_page_info(self) -> dict:
        """Get Facebook Page details."""
        if not self.page_id:
            return {"error": "Page ID not configured"}
        return self._request("GET", self.page_id, params={
            "fields": "id,name,fan_count,followers_count,about,category,website,phone,emails,location,picture"
        })

    def _get_page_access_token(self) -> str:
        """Get the Page access token using the System User token."""
        if not self.page_id or not self.access_token:
            return self.access_token
        result = self._request("GET", self.page_id, params={"fields": "access_token"})
        if "access_token" in result:
            return result["access_token"]
        return self.access_token

    def get_page_posts(self, limit: int = 10) -> dict:
        """Get recent posts from the Facebook Page."""
        if not self.page_id:
            return {"error": "Page ID not configured"}
        # Use Page access token for posts
        page_token = self._get_page_access_token()
        url = f"{GRAPH_API_BASE}/{self.page_id}/posts"
        try:
            resp = requests.get(
                url,
                headers={"Authorization": f"Bearer {page_token}"},
                params={
                    "fields": "id,message,created_time,permalink_url,shares,likes.summary(true),comments.summary(true)",
                    "limit": limit,
                },
                timeout=30,
            )
            if resp.status_code >= 400:
                error = resp.json().get("error", {})
                return {"error": error.get("message", resp.text), "code": error.get("code")}
            return resp.json()
        except requests.RequestException as e:
            return {"error": str(e)}

    def create_page_post(self, message: str, approved: bool = False) -> dict:
        """Create a post on the Facebook Page. Requires explicit approval."""
        if not approved:
            return {"error": "Publishing requires explicit approval. Set approved=True."}
        if not self.page_id:
            return {"error": "Page ID not configured"}
        return self._request("POST", f"{self.page_id}/feed", json_data={"message": message})

    def create_page_video(self, video_path: str, description: str = "", approved: bool = False) -> dict:
        """Upload a video to the Facebook Page. Requires explicit approval."""
        if not approved:
            return {"error": "Publishing requires explicit approval. Set approved=True."}
        if not self.page_id:
            return {"error": "Page ID not configured"}
        page_token = self._get_page_access_token()
        url = f"{GRAPH_API_BASE}/{self.page_id}/videos"
        try:
            with open(video_path, "rb") as f:
                resp = requests.post(
                    url,
                    headers={"Authorization": f"Bearer {page_token}"},
                    data={"description": description, "access_token": page_token},
                    files={"source": (Path(video_path).name, f, "video/mp4")},
                    timeout=300,
                )
            if resp.status_code >= 400:
                error = resp.json().get("error", {})
                return {"error": error.get("message", resp.text), "code": error.get("code")}
            return resp.json()
        except Exception as e:
            return {"error": str(e)}

    def create_instagram_reel(self, video_url: str, caption: str, approved: bool = False) -> dict:
        """Create an Instagram Reel. Requires a publicly accessible video_url. Requires explicit approval."""
        if not approved:
            return {"error": "Publishing requires explicit approval. Set approved=True."}
        if not self.ig_id:
            return {"error": "Instagram ID not configured"}
        # Step 1: Create media container
        container = self._request("POST", f"{self.ig_id}/media", json_data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
        })
        if "error" in container:
            return container
        container_id = container.get("id")
        if not container_id:
            return {"error": "No container ID returned"}
        # Step 2: Wait for video processing (poll up to 60s)
        for _ in range(12):
            time.sleep(5)
            status = self._request("GET", container_id, params={"fields": "status_code"})
            code = status.get("status_code", "")
            if code == "FINISHED":
                break
            if code == "ERROR":
                return {"error": f"Video processing failed: {status}"}
        else:
            return {"error": "Video processing timed out (60s)"}
        # Step 3: Publish
        return self._request("POST", f"{self.ig_id}/media_publish", json_data={
            "creation_id": container_id,
        })

    # ── Instagram ───────────────────────────────────────────────

    def get_instagram_info(self) -> dict:
        """Get Instagram Business account details."""
        if not self.ig_id:
            return {"error": "Instagram ID not configured"}
        return self._request("GET", self.ig_id, params={
            "fields": "id,username,name,biography,followers_count,follows_count,media_count,profile_picture_url,website"
        })

    def get_instagram_media(self, limit: int = 10) -> dict:
        """Get recent media from Instagram account."""
        if not self.ig_id:
            return {"error": "Instagram ID not configured"}
        return self._request("GET", f"{self.ig_id}/media", params={
            "fields": "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp,like_count,comments_count",
            "limit": limit,
        })

    def create_instagram_post(self, image_url: str, caption: str, approved: bool = False) -> dict:
        """Create an Instagram post. Requires explicit approval."""
        if not approved:
            return {"error": "Publishing requires explicit approval. Set approved=True."}
        if not self.ig_id:
            return {"error": "Instagram ID not configured"}
        # Step 1: Create media container
        container = self._request("POST", f"{self.ig_id}/media", json_data={
            "image_url": image_url,
            "caption": caption,
        })
        if "error" in container:
            return container
        # Step 2: Publish
        return self._request("POST", f"{self.ig_id}/media_publish", json_data={
            "creation_id": container.get("id"),
        })

    # ── WhatsApp Cloud API ───────────────────────────────────────

    def get_whatsapp_info(self) -> dict:
        """Get WhatsApp Business account info."""
        if not self.wa_phone_number_id:
            return {"error": "WhatsApp Phone Number ID not configured"}
        return self._request("GET", self.wa_phone_number_id, params={
            "fields": "id,display_phone_number,verified_name,quality_rating,messaging_limit_tier"
        })

    def send_whatsapp_message(self, to: str, message: str, approved: bool = False) -> dict:
        """Send a WhatsApp text message. Requires explicit approval."""
        if not approved:
            return {"error": "Sending messages requires explicit approval. Set approved=True."}
        if not self.wa_phone_number_id:
            return {"error": "WhatsApp Phone Number ID not configured"}
        return self._request("POST", f"{self.wa_phone_number_id}/messages", json_data={
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"body": message},
        })

    def send_whatsapp_template(self, to: str, template_name: str, language: str = "en", components: list = None, approved: bool = False) -> dict:
        """Send a WhatsApp template message. Requires explicit approval."""
        if not approved:
            return {"error": "Sending messages requires explicit approval. Set approved=True."}
        if not self.wa_phone_number_id:
            return {"error": "WhatsApp Phone Number ID not configured"}
        data = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language},
            },
        }
        if components:
            data["template"]["components"] = components
        return self._request("POST", f"{self.wa_phone_number_id}/messages", json_data=data)

    # ── Webhook verification ─────────────────────────────────────

    @staticmethod
    def verify_webhook(mode: str, token: str, challenge: str, verify_token: str) -> Optional[str]:
        """Verify WhatsApp webhook subscription. Returns challenge if valid."""
        if mode == "subscribe" and token == verify_token:
            return challenge
        return None

    # ── Audit logging ────────────────────────────────────────────

    def log_action(self, db: Session, action: str, endpoint: str, status: str, details: str = None):
        """Log a Meta API action to the audit trail."""
        from models import MetaAuditLog
        log = MetaAuditLog(
            action=action,
            endpoint=endpoint,
            status=status,
            details=details,
            created_at=datetime.utcnow(),
        )
        db.add(log)
        db.commit()