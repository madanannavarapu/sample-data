"""Rule engine unit tests: condition evaluation, action execution, resolve_field."""
from services.rule_engine import resolve_field, evaluate_condition, evaluate_rule, execute_action


class FakeCondition:
    def __init__(self, field, operator, value):
        self.field = field
        self.operator = operator
        self.value = value


class FakeRule:
    def __init__(self, conditions=None, is_active=True):
        self.conditions = conditions or []
        self.is_active = is_active


class FakeAction:
    def __init__(self, action_type, target=None, payload=None, rule=None):
        self.action_type = action_type
        self.target = target
        self.payload = payload or {}
        self.rule = rule
        self.rule_id = getattr(rule, "id", 0) if rule else 0


# --- resolve_field ---

def test_resolve_simple_key():
    assert resolve_field({"lead": {"score": 80}}, "lead.score") == 80


def test_resolve_nested():
    assert resolve_field({"activity": {"type": "call"}}, "activity.type") == "call"


def test_resolve_missing_key():
    assert resolve_field({"lead": {}}, "lead.score") is None


def test_resolve_deeply_nested():
    ctx = {"customer": {"billing": {"plan": "premium"}}}
    assert resolve_field(ctx, "customer.billing.plan") == "premium"


# --- evaluate_condition ---

def test_condition_equals_match():
    c = FakeCondition("lead.status", "equals", "new")
    assert evaluate_condition(c, {"lead": {"status": "new"}}) is True


def test_condition_equals_no_match():
    c = FakeCondition("lead.status", "equals", "won")
    assert evaluate_condition(c, {"lead": {"status": "new"}}) is False


def test_condition_gt():
    c = FakeCondition("lead.score", "gt", "50")
    assert evaluate_condition(c, {"lead": {"score": 80}}) is True
    assert evaluate_condition(c, {"lead": {"score": 30}}) is False


def test_condition_gte():
    c = FakeCondition("lead.score", "gte", "50")
    assert evaluate_condition(c, {"lead": {"score": 50}}) is True
    assert evaluate_condition(c, {"lead": {"score": 49}}) is False


def test_condition_lt():
    c = FakeCondition("lead.score", "lt", "50")
    assert evaluate_condition(c, {"lead": {"score": 30}}) is True
    assert evaluate_condition(c, {"lead": {"score": 50}}) is False


def test_condition_lte():
    c = FakeCondition("lead.score", "lte", "50")
    assert evaluate_condition(c, {"lead": {"score": 50}}) is True
    assert evaluate_condition(c, {"lead": {"score": 51}}) is False


def test_condition_gt_zero():
    c = FakeCondition("lead.score", "gt_zero", "")
    assert evaluate_condition(c, {"lead": {"score": 1}}) is True
    assert evaluate_condition(c, {"lead": {"score": 0}}) is False


def test_condition_contains():
    c = FakeCondition("lead.name", "contains", "test")
    assert evaluate_condition(c, {"lead": {"name": "Test Lead"}}) is True
    assert evaluate_condition(c, {"lead": {"name": "Other"}}) is False


def test_condition_case_insensitive():
    c = FakeCondition("lead.status", "equals", "NEW")
    assert evaluate_condition(c, {"lead": {"status": "new"}}) is True


def test_condition_unknown_operator():
    c = FakeCondition("lead.score", "unknown_op", "50")
    assert evaluate_condition(c, {"lead": {"score": 50}}) is False


def test_condition_missing_field():
    c = FakeCondition("lead.nonexistent", "equals", "x")
    assert evaluate_condition(c, {"lead": {}}) is False


# --- evaluate_rule ---

def test_rule_no_conditions_matches():
    rule = FakeRule(conditions=[], is_active=True)
    assert evaluate_rule(rule, {}) is True


def test_rule_inactive():
    rule = FakeRule(conditions=[], is_active=False)
    assert evaluate_rule(rule, {}) is False


def test_rule_all_conditions_match():
    rule = FakeRule([
        FakeCondition("lead.score", "gte", "50"),
        FakeCondition("lead.status", "equals", "new"),
    ])
    ctx = {"lead": {"score": 80, "status": "new"}}
    assert evaluate_rule(rule, ctx) is True


def test_rule_one_condition_fails():
    rule = FakeRule([
        FakeCondition("lead.score", "gte", "50"),
        FakeCondition("lead.status", "equals", "won"),
    ])
    ctx = {"lead": {"score": 80, "status": "new"}}
    assert evaluate_rule(rule, ctx) is False


# --- execute_action ---

def test_execute_notify():
    action = FakeAction("notify", payload={"message": "Alert!"})
    result = execute_action(action, {})
    assert result["action_type"] == "notify"
    assert result["message"] == "Alert!"


def test_execute_notify_default_message():
    action = FakeAction("notify", payload={})
    result = execute_action(action, {})
    assert "triggered" in result["message"]


def test_execute_assign():
    action = FakeAction("assign", target="user_42")
    result = execute_action(action, {})
    assert result["action_type"] == "assign"
    assert result["assigned_to"] == "user_42"


def test_execute_set_status():
    action = FakeAction("set_status", payload={"status": "contacted"})
    result = execute_action(action, {})
    assert result["action_type"] == "set_status"
    assert result["new_status"] == "contacted"


def test_execute_tag():
    action = FakeAction("tag", payload={"tag": "vip"})
    result = execute_action(action, {})
    assert result["action_type"] == "tag"
    assert result["tag"] == "vip"


def test_execute_unknown_type():
    action = FakeAction("send_sms")
    result = execute_action(action, {})
    assert "Unknown action type" in result["note"]
