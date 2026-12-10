"""GovernanceDecision dataclass for Jev-Lite.

Represents a single governance decision with all required fields:
risk, reasons, reviewer requirements, retry policy, escalation info,
paid model authorization status, and audit fields.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ReviewerClass(str, Enum):
    FREE = "FREE"
    ZAI = "ZAI"
    HUMAN = "HUMAN"


class EscalationStatus(str, Enum):
    NONE = "NONE"
    ZAI = "ZAI"
    HUMAN_APPROVAL = "HUMAN_APPROVAL"


class PaidAuthorization(str, Enum):
    PAID_NOT_AUTHORIZED = "PAID_NOT_AUTHORIZED"
    PAID_AUTHORIZED = "PAID_AUTHORIZED"


@dataclass
class GovernanceDecision:
    risk: str
    reasons: list[str]
    reviewer_required: bool
    reviewer_class: ReviewerClass
    max_fix_rounds: int
    escalation_allowed: bool
    paid_model_allowed: bool
    escalation: EscalationStatus = EscalationStatus.NONE
    escalation_reason: Optional[str] = None
    round_number: int = 1
    run_id: Optional[str] = None
    paid_authorization: PaidAuthorization = PaidAuthorization.PAID_NOT_AUTHORIZED

    def to_dict(self) -> dict:
        """Convert to dictionary for audit logging."""
        return {
            "risk": self.risk,
            "reasons": self.reasons,
            "reviewer_required": self.reviewer_required,
            "reviewer_class": self.reviewer_class.value,
            "max_fix_rounds": self.max_fix_rounds,
            "escalation_allowed": self.escalation_allowed,
            "paid_model_allowed": self.paid_model_allowed,
            "escalation": self.escalation.value,
            "escalation_reason": self.escalation_reason,
            "round_number": self.round_number,
            "run_id": self.run_id,
            "paid_authorization": self.paid_authorization.value,
        }

    def __str__(self) -> str:
        lines = [
            f"GOVERNANCE DECISION",
            f"  Risk: {self.risk}",
            f"  Reasons: {', '.join(self.reasons) if self.reasons else 'None'}",
            f"  Reviewer Required: {self.reviewer_required}",
            f"  Reviewer Class: {self.reviewer_class.value}",
            f"  Max Fix Rounds: {self.max_fix_rounds}",
            f"  Round: {self.round_number}/{self.max_fix_rounds}",
            f"  Escalation: {self.escalation.value}",
            f"  Paid Authorization: {self.paid_authorization.value}",
        ]
        return "\n".join(lines)
