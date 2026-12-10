"""Reviewer policy for Jev-Lite governance.

Jev-Lite enforces that ALL risk levels require review.
There is NO normal path where a completed task silently skips review.

Reviewer selection is compatible with existing OpenCode/oh-my-openagent.
Jev-Lite does NOT replace the reviewer implementation; it only governs
whether review is required and what class of reviewer is needed.
"""

from jev_lite.decision import GovernanceDecision, ReviewerClass


# All risk levels require review
REVIEWER_POLICY: dict[str, ReviewerClass] = {
    "LOW": ReviewerClass.FREE,
    "MEDIUM": ReviewerClass.FREE,
    "HIGH": ReviewerClass.FREE,
}


def get_reviewer_policy(risk_level: str) -> dict:
    """Return the reviewer policy for a given risk level.

    Returns:
        dict with keys: required (bool), class (ReviewerClass), max_rounds (int)
    """
    return {
        "required": True,  # ALL risk levels require review
        "class": REVIEWER_POLICY.get(risk_level, ReviewerClass.FREE),
        "max_rounds": 3,
    }


def evaluate_review(decision: GovernanceDecision) -> GovernanceDecision:
    """Evaluate the review requirement for a governance decision.

    Mutates the decision to set reviewer_required and reviewer_class.
    """
    policy = get_reviewer_policy(decision.risk)
    decision.reviewer_required = policy["required"]
    decision.reviewer_class = policy["class"]
    decision.max_fix_rounds = policy["max_rounds"]
    return decision
