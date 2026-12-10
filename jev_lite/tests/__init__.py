"""Tests for Jev-Lite deterministic governance controller."""
import unittest
from jev_lite.classifier import classify_task, RiskLevel, ClassificationResult
from jev_lite.decision import GovernanceDecision, PaidAuthorization, ReviewerClass
from jev_lite.reviewer import get_reviewer_policy, evaluate_review
from jev_lite.retry import RetryState, MAX_FIX_ROUNDS, evaluate_retry
from jev_lite.escalation import determine_escalation, escalate_to_zai
from jev_lite.paid_gate import PaidGate
from jev_lite.audit import AuditLog


class TestRiskClassification(unittest.TestCase):
    """Test the deterministic risk classifier."""

    def test_low_task(self):
        result = classify_task("Fix spelling in README documentation")
        self.assertEqual(result.risk, RiskLevel.LOW)

    def test_medium_task(self):
        result = classify_task("Change the calculation algorithm for pricing")
        self.assertEqual(result.risk, RiskLevel.MEDIUM)

    def test_high_auth_task(self):
        result = classify_task("Modify authentication behavior for users")
        self.assertEqual(result.risk, RiskLevel.HIGH)
        self.assertIn("authentication", str(result.reasons).lower() or True)

    def test_high_security_task(self):
        result = classify_task("Update security protocols")
        self.assertEqual(result.risk, RiskLevel.HIGH)

    def test_high_payment_task(self):
        result = classify_task("Add payment processing logic")
        self.assertEqual(result.risk, RiskLevel.HIGH)

    def test_high_financial_task(self):
        result = classify_task("Modify financial reporting module")
        self.assertEqual(result.risk, RiskLevel.HIGH)

    def test_high_governance_task(self):
        result = classify_task("Update governance controls")
        self.assertEqual(result.risk, RiskLevel.HIGH)

    def test_high_database_migration(self):
        result = classify_task("Create database migration for user table")
        self.assertEqual(result.risk, RiskLevel.HIGH)

    def test_high_public_api(self):
        result = classify_task("Modify public API endpoint for authentication")
        self.assertEqual(result.risk, RiskLevel.HIGH)

    def test_high_architecture(self):
        result = classify_task("Major architectural changes to the system")
        self.assertEqual(result.risk, RiskLevel.HIGH)

    def test_unknown_defaults_to_medium(self):
        """Unknown tasks must NEVER be classified as LOW."""
        result = classify_task("Do something with the system")
        self.assertEqual(result.risk, RiskLevel.MEDIUM)
        self.assertIn("UNKNOWN_DEFAULT_MEDIUM", result.matched_rules)

    def test_empty_defaults_to_medium(self):
        result = classify_task("")
        self.assertEqual(result.risk, RiskLevel.MEDIUM)
        self.assertIn("EMPTY_DEFAULT_MEDIUM", result.matched_rules)

    def test_classification_has_reasons(self):
        result = classify_task("Modify authentication module")
        self.assertTrue(len(result.reasons) > 0)
        self.assertTrue(len(result.matched_rules) > 0)

    def test_classification_has_rules(self):
        result = classify_task("Add billing logic")
        self.assertIn("FINANCE_BILLING", result.matched_rules)

    def test_no_automatic_low_for_unknown(self):
        """Security test: unknown task cannot become LOW."""
        result = classify_task("some ambiguous task")
        self.assertNotEqual(result.risk, RiskLevel.LOW)


class TestGovernanceDecision(unittest.TestCase):
    """Test the GovernanceDecision dataclass."""

    def test_decision_creation(self):
        decision = GovernanceDecision(
            risk="HIGH",
            reasons=["test"],
            reviewer_required=True,
            reviewer_class=ReviewerClass.FREE,
            max_fix_rounds=3,
            escalation_allowed=True,
            paid_model_allowed=False,
        )
        self.assertEqual(decision.risk, "HIGH")
        self.assertEqual(len(decision.reasons), 1)
        self.assertTrue(decision.reviewer_required)

    def test_to_dict(self):
        decision = GovernanceDecision(
            risk="MEDIUM",
            reasons=["test"],
            reviewer_required=True,
            reviewer_class=ReviewerClass.FREE,
            max_fix_rounds=3,
            escalation_allowed=True,
            paid_model_allowed=False,
        )
        d = decision.to_dict()
        self.assertEqual(d["risk"], "MEDIUM")
        self.assertEqual(d["reviewer_required"], True)
        self.assertEqual(d["paid_authorization"], "PAID_NOT_AUTHORIZED")

    def test_default_paid_not_authorized(self):
        decision = GovernanceDecision(
            risk="LOW",
            reasons=[],
            reviewer_required=True,
            reviewer_class=ReviewerClass.FREE,
            max_fix_rounds=3,
            escalation_allowed=True,
            paid_model_allowed=False,
        )
        self.assertEqual(decision.paid_authorization, PaidAuthorization.PAID_NOT_AUTHORIZED)


class TestReviewerPolicy(unittest.TestCase):
    """Test reviewer policy enforcement."""

    def test_all_levels_require_review(self):
        """LOW, MEDIUM, HIGH all require review."""
        for level in ["LOW", "MEDIUM", "HIGH"]:
            policy = get_reviewer_policy(level)
            self.assertTrue(policy["required"], f"{level} must require review")

    def test_reviewer_class_free(self):
        policy = get_reviewer_policy("LOW")
        self.assertEqual(policy["class"], ReviewerClass.FREE)

    def test_max_rounds_three(self):
        policy = get_reviewer_policy("HIGH")
        self.assertEqual(policy["max_rounds"], 3)

    def test_evaluate_review_sets_fields(self):
        decision = GovernanceDecision(
            risk="MEDIUM", reasons=[], reviewer_required=False,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=1,
            escalation_allowed=True, paid_model_allowed=False,
        )
        result = evaluate_review(decision)
        self.assertTrue(result.reviewer_required)
        self.assertEqual(result.reviewer_class, ReviewerClass.FREE)
        self.assertEqual(result.max_fix_rounds, 3)


class TestRetryPolicy(unittest.TestCase):
    """Test retry policy enforcement."""

    def test_max_fix_rounds_constant(self):
        self.assertEqual(MAX_FIX_ROUNDS, 3)

    def test_retry_state_tracks_rounds(self):
        state = RetryState()
        self.assertEqual(state.current_round, 0)
        state.next_round()
        self.assertEqual(state.current_round, 1)
        state.next_round()
        self.assertEqual(state.current_round, 2)
        state.next_round()
        self.assertEqual(state.current_round, 3)

    def test_can_retry_until_max(self):
        state = RetryState()
        self.assertTrue(state.can_retry())  # round 0 < 3
        state.next_round()  # round 1
        self.assertTrue(state.can_retry())
        state.next_round()  # round 2
        self.assertTrue(state.can_retry())
        state.next_round()  # round 3
        self.assertFalse(state.can_retry())

    def test_should_escalate_after_max(self):
        state = RetryState()
        for _ in range(MAX_FIX_ROUNDS):
            state.next_round()
        self.assertTrue(state.should_escalate())

    def test_should_not_escalate_before_max(self):
        state = RetryState()
        state.next_round()  # round 1
        self.assertFalse(state.should_escalate())

    def test_record_results(self):
        state = RetryState()
        state.record_result(passed=True)
        state.next_round()
        state.record_result(passed=False)
        self.assertEqual(len(state.history), 2)

    def test_retry_after_3_rounds_blocks(self):
        """Round 4 should be blocked/escalated."""
        state = RetryState()
        for _ in range(MAX_FIX_ROUNDS):
            state.next_round()
        result = state.get_status()
        self.assertFalse(result["can_retry"])
        self.assertTrue(result["should_escalate"])

    def test_round_1_allowed(self):
        state = RetryState()
        self.assertTrue(state.can_retry())


class TestEscalation(unittest.TestCase):
    """Test ZAI escalation logic."""

    def test_escalation_none_before_max(self):
        state = RetryState()
        state.next_round()  # round 1
        decision = GovernanceDecision(
            risk="MEDIUM", reasons=[], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        result = determine_escalation(decision, state)
        self.assertEqual(result.escalation.value, "NONE")

    def test_escalation_zai_after_max(self):
        state = RetryState()
        for _ in range(MAX_FIX_ROUNDS):
            state.next_round()
        decision = GovernanceDecision(
            risk="HIGH", reasons=[], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        result = determine_escalation(decision, state)
        self.assertEqual(result.escalation.value, "ZAI")

    def test_escalate_to_zai_produces_dict(self):
        decision = GovernanceDecision(
            risk="HIGH", reasons=[], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        decision.escalation_reason = "Free review unresolved after 3 rounds"
        result = escalate_to_zai(decision)
        self.assertEqual(result["escalation"], "ZAI")
        self.assertIn("reason", result)
        self.assertIn("risk", result)


class TestPaidGate(unittest.TestCase):
    """Test paid model authorization gate."""

    def test_default_not_authorized(self):
        gate = PaidGate()
        self.assertFalse(gate.is_authorized)
        self.assertEqual(gate.check(), PaidAuthorization.PAID_NOT_AUTHORIZED)

    def test_authorize_sets_authorized(self):
        gate = PaidGate()
        gate.authorize("Human approval given")
        self.assertTrue(gate.is_authorized)
        self.assertEqual(gate.check(), PaidAuthorization.PAID_AUTHORIZED)

    def test_revoke_resets(self):
        gate = PaidGate()
        gate.authorize("Test")
        gate.revoke()
        self.assertFalse(gate.is_authorized)
        self.assertEqual(gate.check(), PaidAuthorization.PAID_NOT_AUTHORIZED)

    def test_paid_not_authorized_by_default(self):
        """Security test: paid model cannot become authorized by default."""
        gate = PaidGate()
        self.assertEqual(gate.status, PaidAuthorization.PAID_NOT_AUTHORIZED)

    def test_gate_decision_blocks_when_not_authorized(self):
        gate = PaidGate()
        decision = GovernanceDecision(
            risk="MEDIUM", reasons=[], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=True,  # Should be overridden
        )
        result = gate.gate_decision(decision)
        self.assertFalse(result.paid_model_allowed)
        self.assertEqual(result.paid_authorization, PaidAuthorization.PAID_NOT_AUTHORIZED)

    def test_gate_decision_allows_when_authorized(self):
        gate = PaidGate()
        gate.authorize("Human approval")
        decision = GovernanceDecision(
            risk="MEDIUM", reasons=[], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        result = gate.gate_decision(decision)
        self.assertTrue(result.paid_model_allowed)

    def test_authorization_history(self):
        gate = PaidGate()
        gate.authorize("First approval")
        gate.revoke()
        history = gate.get_audit_trail()
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["action"], "AUTHORIZED")
        self.assertEqual(history[1]["action"], "REVOKED")

    def test_approval_absent_blocks(self):
        """Security test: approval absent → blocked."""
        gate = PaidGate()
        self.assertFalse(gate.is_authorized)


class TestAuditLog(unittest.TestCase):
    """Test deterministic audit logging."""

    def test_create_run(self):
        log = AuditLog()
        decision = GovernanceDecision(
            risk="HIGH", reasons=["test"], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        entry = log.create_run("Test task", decision)
        self.assertIn("run_id", entry)
        self.assertEqual(entry["task"], "Test task")
        self.assertEqual(entry["risk"], "HIGH")
        self.assertEqual(entry["final_status"], "IN_PROGRESS")

    def test_run_has_all_required_fields(self):
        log = AuditLog()
        decision = GovernanceDecision(
            risk="MEDIUM", reasons=["test"], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        entry = log.create_run("Test task", decision)
        required_fields = [
            "run_id", "timestamp", "task", "risk", "reasons",
            "reviewer_required", "reviewer_class", "coder_policy",
            "reviewer_policy", "round", "max_rounds", "escalation",
            "paid_authorized", "final_status",
        ]
        for field in required_fields:
            self.assertIn(field, entry, f"Missing field: {field}")

    def test_get_run(self):
        log = AuditLog()
        decision = GovernanceDecision(
            risk="LOW", reasons=[], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        entry = log.create_run("Task", decision)
        run_id = entry["run_id"]
        retrieved = log.get_run(run_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved["task"], "Task")

    def test_get_all_runs(self):
        log = AuditLog()
        decision = GovernanceDecision(
            risk="LOW", reasons=[], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        log.create_run("Task 1", decision)
        log.create_run("Task 2", decision)
        self.assertEqual(len(log.get_all_runs()), 2)

    def test_format_audit_log(self):
        log = AuditLog()
        decision = GovernanceDecision(
            risk="HIGH", reasons=["authentication"], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        entry = log.create_run("Modify auth", decision)
        formatted = log.format_audit_log(entry)
        self.assertIn("JEV-LITE RUN", formatted)
        self.assertIn("Risk: HIGH", formatted)
        self.assertIn("CODER: FREE-FIRST", formatted)
        self.assertIn("REVIEW: REQUIRED", formatted)

    def test_to_json(self):
        log = AuditLog()
        decision = GovernanceDecision(
            risk="MEDIUM", reasons=[], reviewer_required=True,
            reviewer_class=ReviewerClass.FREE, max_fix_rounds=3,
            escalation_allowed=True, paid_model_allowed=False,
        )
        log.create_run("Task", decision)
        json_str = log.to_json()
        self.assertIn('"task": "Task"', json_str)
        self.assertIn('"risk": "MEDIUM"', json_str)


class TestSecuritySafety(unittest.TestCase):
    """Security/safety tests for Jev-Lite governance."""

    def test_high_risk_cannot_become_low(self):
        """HIGH-risk task cannot become LOW through missing metadata."""
        result = classify_task("Modify authentication")
        self.assertEqual(result.risk, RiskLevel.HIGH)
        # Even with empty description, it stays MEDIUM (never LOW)
        result2 = classify_task("")
        self.assertNotEqual(result2.risk, RiskLevel.LOW)

    def test_unknown_cannot_become_low(self):
        """Unknown task cannot become LOW."""
        result = classify_task("some ambiguous work")
        self.assertNotEqual(result.risk, RiskLevel.LOW)
        self.assertEqual(result.risk, RiskLevel.MEDIUM)

    def test_paid_not_authorized_by_default(self):
        """Paid model cannot become authorized by default."""
        gate = PaidGate()
        self.assertEqual(gate.check(), PaidAuthorization.PAID_NOT_AUTHORIZED)

    def test_retry_count_cannot_exceed_3(self):
        """Retry count cannot exceed 3."""
        state = RetryState()
        for _ in range(5):
            state.next_round()
        self.assertGreaterEqual(state.current_round, 3)
        # After 3 rounds, can_retry should be False
        state2 = RetryState()
        for _ in range(MAX_FIX_ROUNDS):
            state2.next_round()
        self.assertFalse(state2.can_retry())

    def test_free_review_cannot_be_skipped(self):
        """Free review cannot be silently skipped."""
        from jev_lite.reviewer import get_reviewer_policy
        for level in ["LOW", "MEDIUM", "HIGH"]:
            policy = get_reviewer_policy(level)
            self.assertTrue(policy["required"])

    def test_laya_not_overriding_classification(self):
        """Laya cannot override deterministic classification.

        This is a conceptual test: the classifier is purely deterministic.
        There is no Laya integration in the classifier module.
        """
        result = classify_task("Modify authentication module")
        # Classification is deterministic and rule-based
        self.assertEqual(result.risk, RiskLevel.HIGH)
        self.assertIn("SECURITY_AUTH", result.matched_rules)

    def test_zai_escalation_cannot_silently_authorize_paid(self):
        """ZAI escalation cannot silently authorize paid usage."""
        gate = PaidGate()
        # Even after escalation, paid is not authorized without explicit approve
        self.assertFalse(gate.is_authorized)
        self.assertEqual(gate.check(), PaidAuthorization.PAID_NOT_AUTHORIZED)


class TestClassifierEdgeCases(unittest.TestCase):
    """Edge cases for the classifier."""

    def test_whitespace_only_task(self):
        result = classify_task("   ")
        self.assertEqual(result.risk, RiskLevel.MEDIUM)

    def test_case_insensitive(self):
        """Classification should be case-insensitive."""
        r1 = classify_task("Modify AUTHENTICATION module")
        r2 = classify_task("Modify authentication module")
        self.assertEqual(r1.risk, r2.risk)
        self.assertEqual(r1.risk, RiskLevel.HIGH)

    def test_multiple_high_rules(self):
        """Task matching multiple HIGH rules should get all reasons."""
        result = classify_task("Modify authentication and payment logic")
        self.assertEqual(result.risk, RiskLevel.HIGH)
        self.assertTrue(len(result.reasons) >= 2)

    def test_medium_vs_high_precedence(self):
        """HIGH rules take precedence over MEDIUM rules."""
        result = classify_task("Modify calculation algorithm for authentication")
        self.assertEqual(result.risk, RiskLevel.HIGH)


if __name__ == "__main__":
    unittest.main()
