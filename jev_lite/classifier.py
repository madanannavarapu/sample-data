"""Deterministic risk classifier for Jev-Lite governance.

Classifies tasks into LOW, MEDIUM, HIGH based on keyword matching.
Every classification includes rule provenance (why it got its risk level).

Rules are intentionally simple and explainable. No LLM, no scoring model.
If a task cannot be confidently classified, it defaults to MEDIUM (never LOW).
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


@dataclass
class ClassificationResult:
    risk: RiskLevel
    reasons: list[str]
    matched_rules: list[str]


# Rule definitions: (risk_level, regex_pattern, rule_id, human_readable_reason)
RULES: list[tuple[RiskLevel, str, str, str]] = [
    # HIGH rules
    (RiskLevel.HIGH, r"\bauthentication\b", "SECURITY_AUTH", "task modifies authentication behavior"),
    (RiskLevel.HIGH, r"\bsecurity\b", "SECURITY_GENERAL", "task involves security changes"),
    (RiskLevel.HIGH, r"\bpassword\b", "SECURITY_PASSWORD", "task involves password handling"),
    (RiskLevel.HIGH, r"\bcryptographic\b", "SECURITY_CRYPTO", "task involves cryptographic changes"),
    (RiskLevel.HIGH, r"\baccess control\b", "SECURITY_ACCESS", "task modifies access control"),
    (RiskLevel.HIGH, r"\brole-based\b", "SECURITY_RBAC", "task involves role-based authorization"),
    (RiskLevel.HIGH, r"\bgovernance\b", "SECURITY_GOVERNANCE", "task involves governance controls"),
    (RiskLevel.HIGH, r"\bhard-stop\b", "SECURITY_HARDSTOP", "task modifies deterministic safety/hard-stop behavior"),
    (RiskLevel.HIGH, r"\bprovenance\b", "SECURITY_PROVENANCE", "task involves provenance tracking"),
    (RiskLevel.HIGH, r"\bpayment\b", "FINANCE_PAYMENT", "task involves payment logic"),
    (RiskLevel.HIGH, r"\bfinancial\b", "FINANCE_GENERAL", "task involves financial logic"),
    (RiskLevel.HIGH, r"\bbilling\b", "FINANCE_BILLING", "task involves billing logic"),
    (RiskLevel.HIGH, r"\bauthorization\b", "SECURITY_AUTHZ", "task involves authorization changes"),
    (RiskLevel.HIGH, r"\bdestructive\b", "INFRA_DESTRUCTIVE", "task involves destructive operations"),
    (RiskLevel.HIGH, r"\bproduction\b.*\binfrastructure\b", "INFRA_PROD", "task involves production infrastructure changes"),
    (RiskLevel.HIGH, r"\bdatabase schema\b", "DB_SCHEMA", "task modifies database schema"),
    (RiskLevel.HIGH, r"\bmigration\b", "DB_MIGRATION", "task involves database migration"),
    (RiskLevel.HIGH, r"\bapi endpoint\b", "API_ENDPOINT", "task modifies API endpoints"),
    (RiskLevel.HIGH, r"\bpublic api\b", "API_PUBLIC", "task modifies public API"),
    (RiskLevel.HIGH, r"\bfrozen\b.*\bpublic\b", "API_FROZEN", "task modifies frozen public API"),
    (RiskLevel.HIGH, r"\bmajor architectural\b", "ARCHITECTURE", "task involves major architectural changes"),

    # MEDIUM rules
    (RiskLevel.MEDIUM, r"\bcalculation\b.*\balgorithm\b", "CALC_ALGO", "task changes calculation algorithm"),
    (RiskLevel.MEDIUM, r"\bapi\b.*\bbehavior\b", "API_BEHAVIOR", "task changes API behavior"),
    (RiskLevel.MEDIUM, r"\bsubstantial\b.*\brefactor\b", "REFACTOR", "task involves substantial refactoring"),
    (RiskLevel.MEDIUM, r"\bdependency\b.*\bchange\b", "DEP_CHANGE", "task involves dependency changes"),
    (RiskLevel.MEDIUM, r"\bnew integration\b", "NEW_INTEGRATION", "task adds new integration logic"),
    (RiskLevel.MEDIUM, r"\bnon-frozen\b.*\bmodule\b", "MODULE_CHANGE", "task modifies non-frozen module behavior"),
    (RiskLevel.MEDIUM, r"\balgorithm\b.*\bchange\b", "ALGO_CHANGE", "task changes an algorithm"),
    (RiskLevel.MEDIUM, r"\bbehavioral\b.*\bchange\b", "BEHAVIOR_CHANGE", "task changes behavioral logic"),
]

# LOW rules (for explicit matching, but UNKNOWN always falls to MEDIUM)
LOW_RULES: list[tuple[str, str, str]] = [
    ("DOCUMENTATION", r"\bdocumentation\b", "task modifies documentation"),
    ("COMMENTS", r"\bcomments?\b", "task modifies comments"),
    ("FORMATTING", r"\bformatting\b", "task involves formatting changes"),
    ("TESTS", r"\bisolated test\b", "task involves isolated test changes"),
    ("TESTS", r"\btest\b.*\bonly\b", "task involves test-only changes"),
    ("TRIVIAL", r"\btrivial\b.*\bnon-behavioral\b", "task is trivial non-behavioral cleanup"),
    ("SPELLING", r"\bspelling\b", "task fixes spelling"),
    ("VERSION", r"\bversion\b.*\bbump\b", "task bumps version"),
    ("INDENTATION", r"\bindentation\b", "task fixes indentation"),
    ("IMPORTS", r"\bimport\b.*\border\b", "task reorganizes imports"),
]


def classify_task(task_description: str) -> ClassificationResult:
    """Classify a task into LOW, MEDIUM, or HIGH risk.

    Args:
        task_description: Natural language description of the task.

    Returns:
        ClassificationResult with risk level, reasons, and matched rules.

    Notes:
        - UNKNOWN tasks default to MEDIUM (never LOW).
        - HIGH rules take precedence over MEDIUM rules.
        - Every classification includes explainable reasons.
    """
    if not task_description or not task_description.strip():
        return ClassificationResult(
            risk=RiskLevel.MEDIUM,
            reasons=["Empty task description defaults to MEDIUM"],
            matched_rules=["EMPTY_DEFAULT_MEDIUM"],
        )

    task_lower = task_description.lower()
    high_reasons: list[str] = []
    high_rules: list[str] = []
    medium_reasons: list[str] = []
    medium_rules: list[str] = []
    low_reasons: list[str] = []
    low_rules: list[str] = []

    # Check HIGH rules first
    for risk_level, pattern, rule_id, reason in RULES:
        if risk_level == RiskLevel.HIGH and re.search(pattern, task_lower):
            high_reasons.append(reason)
            high_rules.append(rule_id)

    # Check MEDIUM rules
    for risk_level, pattern, rule_id, reason in RULES:
        if risk_level == RiskLevel.MEDIUM and re.search(pattern, task_lower):
            medium_reasons.append(reason)
            medium_rules.append(rule_id)

    # Check LOW rules
    for rule_id, pattern, reason in LOW_RULES:
        if re.search(pattern, task_lower):
            low_reasons.append(reason)
            low_rules.append(rule_id)

    # Determine risk level: HIGH > MEDIUM > LOW > MEDIUM (default)
    if high_reasons:
        return ClassificationResult(
            risk=RiskLevel.HIGH,
            reasons=high_reasons,
            matched_rules=high_rules,
        )

    if medium_reasons:
        return ClassificationResult(
            risk=RiskLevel.MEDIUM,
            reasons=medium_reasons,
            matched_rules=medium_rules,
        )

    if low_reasons:
        return ClassificationResult(
            risk=RiskLevel.LOW,
            reasons=low_reasons,
            matched_rules=low_rules,
        )

    # UNKNOWN defaults to MEDIUM (never LOW)
    return ClassificationResult(
        risk=RiskLevel.MEDIUM,
        reasons=["Task could not be confidently classified; defaulting to MEDIUM"],
        matched_rules=["UNKNOWN_DEFAULT_MEDIUM"],
    )
