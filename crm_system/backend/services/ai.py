"""OpenRouter AI service — activity categorization and recommendations."""
import os
import json
import logging
import requests

logger = logging.getLogger(__name__)

_API_URL = "https://openrouter.ai/api/v1/chat/completions"
_MODEL = "openai/gpt-4o-mini"

_SYSTEM_PROMPT = (
    "You are a CRM AI assistant. Given an activity title and description, "
    "respond with JSON: {\"category\":\"call|email|meeting|note|status_change\", "
    "\"suggested_next_action\":\"...\", \"summary\":\"...\"}. "
    "No markdown, no code fences — only raw JSON."
)


def _call_llm(messages: list) -> dict | None:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        logger.warning("OPENROUTER_API_KEY not set")
        return None
    try:
        resp = requests.post(
            _API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={"model": _MODEL, "messages": messages, "temperature": 0},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)
    except Exception as e:
        logger.error("OpenRouter call failed: %s", e)
        return None


def categorize_activity(title: str, description: str = "") -> dict:
    """Returns {category, suggested_next_action, summary} or fallback."""
    result = _call_llm([
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": f"Title: {title}\nDescription: {description}"},
    ])
    if result:
        return result
    return {"category": "note", "suggested_next_action": "Review activity", "summary": title}


def suggest_next_action(lead_info: dict) -> dict:
    """Given lead {name, status, score, source, recent_activity}, return suggested action."""
    prompt = (
        f"Lead: {lead_info.get('name')}, status: {lead_info.get('status')}, "
        f"score: {lead_info.get('score')}, source: {lead_info.get('source')}, "
        f"last activity: {lead_info.get('recent_activity', 'none')}. "
        "Suggest the single best next action for a salesperson. "
        'Respond JSON: {"action":"...", "reason":"..."}. No markdown, raw JSON only.'
    )
    result = _call_llm([
        {"role": "system", "content": "You are a sales CRM assistant. Return only JSON."},
        {"role": "user", "content": prompt},
    ])
    if result:
        return result
    return {"action": "Follow up with lead", "reason": "Default suggestion"}
