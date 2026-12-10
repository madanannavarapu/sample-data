"""ZAI escalation policy for Jev-Lite.

After FREE review fails for 3 rounds, Jev-Lite produces a deterministic
decision identifying ZAI as the next escalation step.

PAID model usage is NOT automatically invoked. Actual paid invocation
remains subject to the paid-model authorization gate.
"""

from jev_lite.decision import GovernanceDecision, EscalationStatus
from jev_lite.retry import RetryState, MAX_FIX_ROUNDS


def determine_escalation(decision: GovernanceDecision, retry_state: RetryState) -> GovernanceDecision:
    """Determine if ZAI escalation is warranted.

    After FREE review fails for MAX_FIX_ROUNDS (3), sets escalation to ZAI.
    Does NOT automatically invoke paid models.

    Returns:
        The decision with escalation set to ZAI if applicable.
    """
    if retry_state.should_escalate():
        decision.escalation = EscalationStatus.ZAI
        decision.escalation_reason = (
            f"Free review unresolved after {MAX_FIX_ROUNDS} rounds"
        )
    else:
        decision.escalation = EscalationStatus.NONE
        decision.escalation_reason = None

    return decision


def escalate_to_zai(decision: GovernanceDecision) -> dict:
    """Produce a ZAI escalation decision.

    Returns a structured result indicating the escalation.
    Actual paid model invocation is gated separately.
    """
    return {
        "escalation": EscalationStatus.ZAI.value,
        "reason": decision.escalation_reason or "Free review unresolved",
        "risk": decision.risk,
        "round": decision.round_number,
        "paid_model_allowed": decision.paid_model_allowed,
        "note": "Escalation decision produced; paid invocation requires explicit authorization",
    }
