"""Rules API endpoints — CRUD + evaluation."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from services.auth import get_current_user
from models import Rule, RuleCondition, RuleAction, User
from services.rule_engine import evaluate_and_execute

router = APIRouter()


# --- Schemas ---

class RuleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    conditions: list[dict] = []  # [{field, operator, value, priority}]
    actions: list[dict] = []  # [{action_type, target, payload, priority}]
    is_active: bool = True


class RuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    conditions: Optional[list[dict]] = None
    actions: Optional[list[dict]] = None


class ConditionCreate(BaseModel):
    field: str
    operator: str
    value: str
    priority: int = 0


class ActionCreate(BaseModel):
    action_type: str
    target: Optional[str] = None
    payload: dict = {}
    priority: int = 0


# --- Endpoints ---

@router.get("")
def list_rules(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rules = db.query(Rule).order_by(Rule.id).all()
    return [_rule_dict(r) for r in rules]


@router.post("", status_code=201)
def create_rule(body: RuleCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rule = Rule(name=body.name, description=body.description, is_active=body.is_active)
    db.add(rule)
    db.flush()
    for c in body.conditions:
        db.add(RuleCondition(rule_id=rule.id, **c))
    for a in body.actions:
        db.add(RuleAction(rule_id=rule.id, **a))
    db.commit()
    db.refresh(rule)
    return _rule_dict(rule)


@router.get("/{rule_id}")
def get_rule(rule_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rule = db.get(Rule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    return _rule_dict(rule)


@router.put("/{rule_id}")
def update_rule(rule_id: int, body: RuleUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rule = db.get(Rule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        if k in ("conditions", "actions"):
            continue
        setattr(rule, k, v)
    if body.conditions is not None:
        db.query(RuleCondition).filter(RuleCondition.rule_id == rule_id).delete()
        for c in body.conditions:
            db.add(RuleCondition(rule_id=rule_id, **c))
    if body.actions is not None:
        db.query(RuleAction).filter(RuleAction.rule_id == rule_id).delete()
        for a in body.actions:
            db.add(RuleAction(rule_id=rule_id, **a))
    db.commit()
    db.refresh(rule)
    return _rule_dict(rule)


@router.delete("/{rule_id}", status_code=204)
def delete_rule(rule_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rule = db.get(Rule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    db.delete(rule)
    db.commit()


@router.post("/{rule_id}/evaluate")
def evaluate_rule(rule_id: int, entity_type: str, entity_id: int, entity_data: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Manually evaluate a rule against given context data."""
    rule = db.get(Rule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    from services.rule_engine import evaluate_rule as _eval, execute_action
    context = {entity_type: entity_data}
    matched = _eval(rule, context)
    if not matched:
        return {"rule_id": rule_id, "name": rule.name, "matched": False, "results": []}
    results = []
    for action in rule.actions:
        results.append(execute_action(action, context))
    return {"rule_id": rule_id, "name": rule.name, "matched": True, "results": results}


@router.post("/evaluate")
def evaluate_all_rules(entity_type: str, entity_id: int, entity_data: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Evaluate all active rules against the given entity context."""
    results = evaluate_and_execute(db, entity_type, entity_id, entity_data)
    return {"entity_type": entity_type, "entity_id": entity_id, "results": results}


# --- Helpers ---

def _rule_dict(r: Rule) -> dict:
    return {
        "id": r.id,
        "name": r.name,
        "description": r.description,
        "is_active": r.is_active,
        "conditions": [
            {"id": c.id, "field": c.field, "operator": c.operator, "value": c.value, "priority": c.priority}
            for c in r.conditions
        ],
        "actions": [
            {"id": a.id, "action_type": a.action_type, "target": a.target, "payload": a.payload, "priority": a.priority}
            for a in r.actions
        ],
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }
