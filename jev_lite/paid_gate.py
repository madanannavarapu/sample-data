"""Paid model authorization gate for Jev-Lite governance.

Enforces PAID_NOT_AUTHORIZED as the default state.
No model may be treated as authorized merely because an existing
provider can reach it.

Requires explicit human approval before a paid model can be used.
Never: omniroute/auto → possibly paid → automatically execute.
"""

from jev_lite.decision import GovernanceDecision, PaidAuthorization


class PaidGate:
    """Deterministic paid model authorization gate."""

    def __init__(self):
        self._authorized: bool = False
        self._authorization_history: list[dict] = []

    @property
    def status(self) -> PaidAuthorization:
        """Current authorization status."""
        return PaidAuthorization.PAID_AUTHORIZED if self._authorized else PaidAuthorization.PAID_NOT_AUTHORIZED

    @property
    def is_authorized(self) -> bool:
        """Whether paid models are currently authorized."""
        return self._authorized

    def authorize(self, reason: str = "") -> None:
        """Explicitly authorize paid model usage (requires human approval).

        Args:
            reason: The reason for authorization (audit trail).
        """
        self._authorized = True
        self._authorization_history.append({
            "action": "AUTHORIZED",
            "reason": reason,
        })

    def revoke(self) -> None:
        """Revoke paid model authorization."""
        self._authorized = False
        self._authorization_history.append({
            "action": "REVOKED",
            "reason": "",
        })

    def check(self) -> PaidAuthorization:
        """Check if paid models are authorized.

        Default: PAID_NOT_AUTHORIZED.
        Only returns PAID_AUTHORIZED after explicit .authorize() call.
        """
        return self.status

    def gate_decision(self, decision: GovernanceDecision) -> GovernanceDecision:
        """Apply the paid gate to a governance decision.

        If not authorized, sets paid_model_allowed=False.
        If authorized, sets paid_model_allowed=True.
        """
        decision.paid_model_allowed = self._authorized
        decision.paid_authorization = self.status
        return decision

    def get_audit_trail(self) -> list[dict]:
        """Get the authorization history for audit purposes."""
        return self._authorization_history.copy()


def create_paid_gate() -> PaidGate:
    """Factory: create a new PaidGate with default PAID_NOT_AUTHORIZED."""
    return PaidGate()
