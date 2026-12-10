"""Retry policy for Jev-Lite governance.

Enforces MAX_FIX_ROUNDS = 3.
State tracks: round 1, round 2, round 3.
After 3 unsuccessful fix/review cycles, ZAI escalation is triggered.

No infinite loops. No permanent multi-agent debate.
"""

from jev_lite.decision import GovernanceDecision, EscalationStatus


MAX_FIX_ROUNDS = 3


class RetryState:
    """Tracks the current retry round state."""

    def __init__(self):
        self.current_round: int = 0
        self.history: list[dict] = []

    def next_round(self) -> int:
        """Advance to the next round. Returns the new round number."""
        self.current_round += 1
        return self.current_round

    def can_retry(self) -> bool:
        """Check if more fix rounds are allowed."""
        return self.current_round < MAX_FIX_ROUNDS

    def record_result(self, passed: bool, note: str = "") -> None:
        """Record the result of a fix/review cycle."""
        self.history.append({
            "round": self.current_round,
            "passed": passed,
            "note": note,
        })

    def should_escalate(self) -> bool:
        """Check if ZAI escalation should be triggered."""
        return self.current_round >= MAX_FIX_ROUNDS

    def get_status(self) -> dict:
        """Get current retry status."""
        return {
            "current_round": self.current_round,
            "max_rounds": MAX_FIX_ROUNDS,
            "can_retry": self.can_retry(),
            "should_escalate": self.should_escalate(),
            "history": self.history,
        }


def evaluate_retry(decision: GovernanceDecision, retry_state: RetryState) -> GovernanceDecision:
    """Evaluate the retry state and determine if escalation is needed.

    After 3 unsuccessful fix/review cycles, sets escalation to ZAI.
    """
    retry_state.record_result(passed=False)
    retry_state.next_round()

    if retry_state.should_escalate():
        decision.escalation = EscalationStatus.ZAI
        decision.escalation_reason = (
            f"Free review unresolved after {MAX_FIX_ROUNDS} rounds"
        )
    else:
        decision.escalation = EscalationStatus.NONE
        decision.escalation_reason = None

    return decision


def evaluate_retry_success(decision: GovernanceDecision, retry_state: RetryState) -> GovernanceDecision:
    """Record a successful fix/review cycle."""
    retry_state.record_result(passed=True)
    return decision
