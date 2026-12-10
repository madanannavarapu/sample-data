"""Jev-Lite: Deterministic Governance Controller for OpenCode + oh-my-openagent.

Jev-Lite is a small deterministic governance controller. It does NOT:
- Call LLMs
- Route models
- Replace OpenCode or oh-my-openagent
- Integrate with Laya

Its job is to classify task risk, enforce review policy, track retry rounds,
control paid model authorization, and produce audit records.
"""

from jev_lite.classifier import classify_task
from jev_lite.decision import GovernanceDecision
from jev_lite.controller import JevLiteController
from jev_lite.paid_gate import PaidGate
from jev_lite.audit import AuditLog

__version__ = "1.0.0"
__phase__ = "1B"


def governance_decision(task_description: str) -> GovernanceDecision:
    """Convenience: classify a task and return a GovernanceDecision."""
    classification = classify_task(task_description)
    controller = JevLiteController()
    return controller.make_decision(task_description, classification)
