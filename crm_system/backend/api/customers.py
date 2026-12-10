"""Customers API endpoints."""
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from services.auth import get_current_user
from models import (
    Customer, Payment, CustomerFeature, Issue, Feedback,
    Activity, ActivityType, IssueStatus, IssuePriority, User,
)

router = APIRouter()


# --- Schemas ---

class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company_name: Optional[str] = None


class PaymentCreate(BaseModel):
    amount: float
    payment_type: Optional[str] = "subscription"
    status: Optional[str] = "pending"
    invoice_number: Optional[str] = None


class FeatureCreate(BaseModel):
    feature_name: str
    status: Optional[str] = "active"
    price: Optional[float] = None


class IssueCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority: Optional[str] = "medium"


class IssueUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    description: Optional[str] = None


class FeedbackCreate(BaseModel):
    rating: int
    comments: Optional[str] = None


# --- List / Get ---

@router.get("")
def list_customers(
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Customer)
    if search:
        q = q.filter(Customer.name.ilike(f"%{search}%"))
    customers = q.order_by(Customer.created_at.desc()).offset(skip).limit(limit).all()
    return [_cust_dict(c) for c in customers]


@router.get("/{cust_id}")
def get_customer(cust_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    return _cust_dict(cust)


@router.put("/{cust_id}")
def update_customer(cust_id: int, body: CustomerUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(cust, k, v)
    db.commit()
    db.refresh(cust)
    return _cust_dict(cust)


# --- Activities ---

@router.get("/{cust_id}/activities")
def get_customer_activities(cust_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    activities = (
        db.query(Activity)
        .filter(Activity.customer_id == cust_id)
        .order_by(Activity.created_at.desc())
        .all()
    )
    return [_act_dict(a) for a in activities]


# --- Payments ---

@router.get("/{cust_id}/payments")
def get_customer_payments(cust_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    payments = db.query(Payment).filter(Payment.customer_id == cust_id).order_by(Payment.created_at.desc()).all()
    return [{"id": p.id, "amount": p.amount, "payment_type": p.payment_type,
             "status": p.status, "invoice_number": p.invoice_number,
             "created_at": p.created_at.isoformat() if p.created_at else None} for p in payments]


@router.post("/{cust_id}/payments", status_code=201)
def add_payment(cust_id: int, body: PaymentCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    payment = Payment(customer_id=cust_id, **body.model_dump())
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return {"id": payment.id, "amount": payment.amount, "status": payment.status}


# --- Features ---

@router.get("/{cust_id}/features")
def get_customer_features(cust_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    features = db.query(CustomerFeature).filter(CustomerFeature.customer_id == cust_id).all()
    return [{"id": f.id, "feature_name": f.feature_name, "status": f.status, "price": f.price} for f in features]


@router.post("/{cust_id}/features", status_code=201)
def add_feature(cust_id: int, body: FeatureCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    feature = CustomerFeature(customer_id=cust_id, **body.model_dump())
    db.add(feature)
    db.commit()
    db.refresh(feature)
    return {"id": feature.id, "feature_name": feature.feature_name, "status": feature.status}


# --- Issues ---

@router.get("/{cust_id}/issues")
def get_customer_issues(cust_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    issues = db.query(Issue).filter(Issue.customer_id == cust_id).order_by(Issue.created_at.desc()).all()
    return [{"id": i.id, "title": i.title, "status": i.status.value if i.status else None,
             "priority": i.priority.value if i.priority else None,
             "created_at": i.created_at.isoformat() if i.created_at else None} for i in issues]


@router.post("/{cust_id}/issues", status_code=201)
def add_issue(cust_id: int, body: IssueCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    issue = Issue(customer_id=cust_id, **body.model_dump())
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return {"id": issue.id, "title": issue.title, "status": issue.status.value}


@router.put("/issues/{issue_id}")
def update_issue(issue_id: int, body: IssueUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    issue = db.get(Issue, issue_id)
    if not issue:
        raise HTTPException(404, "Issue not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(issue, k, v)
    if body.status == "resolved":
        issue.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(issue)
    return {"id": issue.id, "title": issue.title, "status": issue.status.value}


# --- Feedback ---

@router.get("/{cust_id}/feedback")
def get_customer_feedback(cust_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    items = db.query(Feedback).filter(Feedback.customer_id == cust_id).order_by(Feedback.created_at.desc()).all()
    return [{"id": f.id, "rating": f.rating, "comments": f.comments,
             "created_at": f.created_at.isoformat() if f.created_at else None} for f in items]


@router.post("/{cust_id}/feedback", status_code=201)
def add_feedback(cust_id: int, body: FeedbackCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cust = db.get(Customer, cust_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    fb = Feedback(customer_id=cust_id, **body.model_dump())
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "rating": fb.rating}


# --- Helpers ---

def _cust_dict(c: Customer) -> dict:
    return {
        "id": c.id,
        "lead_id": c.lead_id,
        "name": c.name,
        "email": c.email,
        "phone": c.phone,
        "company_name": c.company_name,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


def _act_dict(a: Activity) -> dict:
    return {
        "id": a.id,
        "activity_type": a.activity_type.value if a.activity_type else None,
        "title": a.title,
        "description": a.description,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }
