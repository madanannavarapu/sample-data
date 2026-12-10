"""Deterministic audit logging for Jev-Lite governance runs.

Every Jev-Lite run produces a structured audit record with all
required fields: run_id, timestamp, task, risk, reasons, reviewer
policy, coder policy, retry round, escalation, paid authorization,
and final status.
"""

import json
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from jev_lite.decision import GovernanceDecision


class AuditLog:
    """Deterministic audit log for governance decisions."""

    def __init__(self):
        self._entries: list[dict] = []

    def create_run(
        self,
        task: str,
        decision: GovernanceDecision,
        coder_policy: str = "FREE-FIRST",
        final_status: str = "IN_PROGRESS",
    ) -> dict:
        """Create a new audit run entry."""
        run_id = str(uuid4())
        entry = {
            "run_id": run_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "task": task,
            "risk": decision.risk,
            "reasons": decision.reasons,
            "reviewer_required": decision.reviewer_required,
            "reviewer_class": decision.reviewer_class.value,
            "coder_policy": coder_policy,
            "reviewer_policy": f"{decision.reviewer_class.value} (required)",
            "round": decision.round_number,
            "max_rounds": decision.max_fix_rounds,
            "escalation": decision.escalation.value,
            "escalation_reason": decision.escalation_reason,
            "paid_authorized": decision.paid_authorization.value,
            "final_status": final_status,
        }
        self._entries.append(entry)
        return entry

    def update_run(self, run_id: str, updates: dict) -> Optional[dict]:
        """Update an existing run entry."""
        for entry in self._entries:
            if entry["run_id"] == run_id:
                entry.update(updates)
                return entry
        return None

    def get_run(self, run_id: str) -> Optional[dict]:
        """Get a specific run by ID."""
        for entry in self._entries:
            if entry["run_id"] == run_id:
                return entry
        return None

    def get_all_runs(self) -> list[dict]:
        """Get all audit entries."""
        return self._entries.copy()

    def format_audit_log(self, entry: dict) -> str:
        """Format an audit entry as a human-readable string."""
        lines = [
            f"JEV-LITE RUN",
            f"",
            f"Task: {entry['task']}",
            f"",
            f"Risk: {entry['risk']}",
            f"Reason: {', '.join(entry['reasons']) if entry['reasons'] else 'None'}",
            f"",
            f"CODER: {entry['coder_policy']}",
            f"REVIEW: {'REQUIRED' if entry['reviewer_required'] else 'NOT REQUIRED'}",
            f"REVIEWER: {entry['reviewer_class']}",
            f"ROUND: {entry['round']}/{entry['max_rounds']}",
            f"",
            f"PAID MODEL: {'YES' if entry['paid_authorized'] == 'PAID_AUTHORIZED' else 'NO'}",
            f"ESCALATION: {entry['escalation']}",
            f"",
            f"STATUS: {entry['final_status']}",
        ]
        return "\n".join(lines)

    def to_json(self) -> str:
        """Export all audit entries as JSON."""
        return json.dumps(self._entries, indent=2, default=str)
