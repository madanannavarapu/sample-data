"""Main Jev-Lite governance controller.

Ties together: risk classification, reviewer policy, retry policy,
ZAI escalation, paid model gate, and audit logging.

Usage:
    controller = JevLiteController()
    decision = controller.make_decision("Modify authentication module")
    audit_entry = controller.run("Modify authentication module")
"""

import uuid
from typing import Optional

from jev_lite.classifier import classify_task, ClassificationResult
from jev_lite.decision import GovernanceDecision, EscalationStatus
from jev_lite.reviewer import evaluate_review
from jev_lite.retry import RetryState, evaluate_retry
from jev_lite.escalation import determine_escalation
from jev_lite.paid_gate import PaidGate, create_paid_gate
from jev_lite.audit import AuditLog


class JevLiteController:
    """Main governance controller for Jev-Lite.

    Orchestrates the full governance pipeline:
    1. Classify task risk
    2. Determine reviewer requirements
    3. Track retry rounds
    4. Control paid model authorization
    5. Produce audit records
    """

    def __init__(self, paid_gate: Optional[PaidGate] = None, audit_log: Optional[AuditLog] = None):
        self.paid_gate = paid_gate or create_paid_gate()
        self.audit_log = audit_log or AuditLog()
        self._retry_state = RetryState()

    def make_decision(self, task_description: str, classification: Optional[ClassificationResult] = None) -> GovernanceDecision:
        """Make a governance decision for a task.

        Args:
            task_description: Natural language task description.
            classification: Pre-computed classification (optional).

        Returns:
            GovernanceDecision with all fields populated.
        """
        if classification is None:
            classification = classify_task(task_description)

        decision = GovernanceDecision(
            risk=classification.risk.value,
            reasons=classification.reasons,
            reviewer_required=True,  # ALL risk levels require review
            reviewer_class=self._get_reviewer_class(classification.risk.value),
            max_fix_rounds=3,
            escalation_allowed=True,
            paid_model_allowed=self.paid_gate.is_authorized,
        )

        # Apply reviewer policy
        decision = evaluate_review(decision)

        # Apply paid gate
        decision = self.paid_gate.gate_decision(decision)

        return decision

    def run(self, task_description: str, coder_policy: str = "FREE-FIRST") -> dict:
        """Run the full governance pipeline for a task.

        Returns:
            dict with decision and audit entry.
        """
        classification = classify_task(task_description)
        decision = self.make_decision(task_description, classification)
        decision.round_number = self._retry_state.current_round + 1

        # Create audit entry
        audit_entry = self.audit_log.create_run(
            task=task_description,
            decision=decision,
            coder_policy=coder_policy,
            final_status="IN_PROGRESS",
        )

        return {
            "decision": decision,
            "classification": classification,
            "audit_entry": audit_entry,
            "audit_log_format": self.audit_log.format_audit_log(audit_entry),
        }

    def complete_round(self, passed: bool, note: str = "") -> dict:
        """Complete a fix/review round and check for escalation.

        Args:
            passed: Whether the fix/review passed.
            note: Optional note about the round result.

        Returns:
            dict with updated decision and escalation status.
        """
        from jev_lite.decision import GovernanceDecision as GD

        self._retry_state.record_result(passed)
        self._retry_state.next_round()

        # Create a dummy decision for escalation evaluation
        # In practice, this would use the actual decision
        escalation_decision = GD(
            risk="MEDIUM",
            reasons=[],
            reviewer_required=True,
            reviewer_class=self._get_reviewer_class("MEDIUM"),
            max_fix_rounds=3,
            escalation_allowed=True,
            paid_model_allowed=self.paid_gate.is_authorized,
        )

        decision = evaluate_retry(escalation_decision, self._retry_state)
        decision = determine_escalation(decision, self._retry_state)

        if self._retry_state.should_escalate():
            escalation_info = {
                "escalation": EscalationStatus.ZAI.value,
                "reason": f"Free review unresolved after {self._retry_state.current_round} rounds",
            }
        else:
            escalation_info = {"escalation": EscalationStatus.NONE.value, "reason": None}

        return {
            "round": self._retry_state.current_round,
            "passed": passed,
            "can_retry": self._retry_state.can_retry(),
            "escalation": escalation_info,
            "retry_status": self._retry_state.get_status(),
        }

    def _get_reviewer_class(self, risk: str) -> str:
        """Get the reviewer class for a risk level."""
        return "FREE"

    def authorize_paid(self, reason: str = "") -> None:
        """Explicitly authorize paid model usage (requires human approval)."""
        self.paid_gate.authorize(reason)

    def revoke_paid(self) -> None:
        """Revoke paid model authorization."""
        self.paid_gate.revoke()

    def get_audit_log(self) -> str:
        """Get formatted audit log."""
        entries = self.audit_log.get_all_runs()
        if not entries:
            return "No audit entries yet."
        return "\n\n---\n\n".join(
            self.audit_log.format_audit_log(e) for e in entries
        )
