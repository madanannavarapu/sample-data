"""Rule engine: evaluate rules and execute actions."""
import importlib
from datetime import datetime, timezone
from typing import Any, Dict, List
from sqlalchemy.orm import Session
from models import Rule, RuleCondition, RuleAction, Activity

# Supported operators and their evaluation functions
OPERATORS = {
    "equals": lambda actual, expected: str(actual).lower() == expected.lower(),
    "ne": lambda actual, expected: str(actual).lower() != expected.lower(),
    "gt": lambda actual, expected: float(actual) > float(expected),
    "gte": lambda actual, expected: float(actual) >= float(expected),
    "lt": lambda actual, expected: float(actual) < float(expected),
    "lte": lambda actual, expected: float(actual) <= float(expected),
    "gt_zero": lambda actual, _: float(actual) > 0,
    "contains": lambda actual, expected: expected.lower() in str(actual).lower(),
}

# Resolved entity field mapping — dot notation
def resolve_field(entity: dict, field: str) -> Any:
    """Resolve a dotted field path like 'lead.status' from a context dict."""
    parts = field.split(".")
    current: Any = entity
    for part in parts:
        if isinstance(current, dict):
            current = current.get(part)
        elif hasattr(current, part):
            current = getattr(current, part)
        else:
            return None
    return current


def evaluate_condition(condition: RuleCondition, context: dict) -> bool:
    actual = resolve_field(context, condition.field)
    if actual is None:
        return False
    op = OPERATORS.get(condition.operator)
    if op is None:
        return False
    return op(actual, condition.value)


def evaluate_rule(rule: Rule, context: dict) -> bool:
    if not rule.is_active:
        return False
    if not rule.conditions:
        return True
    return all(evaluate_condition(c, context) for c in rule.conditions)


def execute_action(action: RuleAction, context: dict) -> dict:
    """Execute a rule action. Returns a result dict."""
    result = {
        "action_type": action.action_type,
        "target": action.target,
        "rule_id": action.rule_id,
        "executed_at": datetime.now(timezone.utc).isoformat(),
    }
    if action.action_type == "notify":
        result["message"] = action.payload.get(
            "message",
            f"Rule '{action.rule.name if action.rule else 'unknown'}' triggered",
        )
    elif action.action_type == "assign":
        result["assigned_to"] = action.target
    elif action.action_type == "set_status":
        result["new_status"] = action.payload.get("status")
    elif action.action_type == "tag":
        result["tag"] = action.payload.get("tag")
    else:
        result["note"] = f"Unknown action type: {action.action_type}"
    return result


def evaluate_and_execute(db: Session, entity_type: str, entity_id: int, entity_data: dict) -> List[dict]:
    """Evaluate all active rules for an entity and execute matching actions.
    Returns list of action results.
    """
    rules = db.query(Rule).filter(Rule.is_active == True).all()
    context = {entity_type: entity_data}
    results = []
    for rule in rules:
        if evaluate_rule(rule, context):
            for action in rule.actions:
                result = execute_action(action, context)
                results.append(result)
    return results
