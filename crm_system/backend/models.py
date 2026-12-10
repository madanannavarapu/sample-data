"""SQLAlchemy models for CRM."""
import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, Float, DateTime, Enum, ForeignKey, JSON, Boolean
)
from sqlalchemy.orm import relationship
from database import Base


def utcnow():
    return datetime.now(timezone.utc)


# --- Enums ---

class LeadStatus(str, enum.Enum):
    new = "new"
    contacted = "contacted"
    qualified = "qualified"
    proposal = "proposal"
    won = "won"
    lost = "lost"


class ActivityType(str, enum.Enum):
    call = "call"
    email = "email"
    note = "note"
    meeting = "meeting"
    status_change = "status_change"


class IssueStatus(str, enum.Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"


class IssuePriority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class UserRole(str, enum.Enum):
    admin = "admin"
    sales = "sales"
    support = "support"


# --- Models ---

class UserRole(str, enum.Enum):
    admin = "admin"
    sales = "sales"
    support = "support"


# --- Models ---

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, default=1)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    role = Column(Enum(UserRole), default=UserRole.sales)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    activities = relationship("Activity", back_populates="user")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, default=1)
    name = Column(String(255), nullable=False)
    email = Column(String(255))
    phone = Column(String(50))
    company = Column(String(255))
    source = Column(String(100))
    status = Column(Enum(LeadStatus), default=LeadStatus.new)
    score = Column(Integer, default=0)
    notes = Column(Text)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    activities = relationship("Activity", back_populates="lead", cascade="all, delete-orphan")
    comments = relationship("LeadComment", back_populates="lead", cascade="all, delete-orphan")


class LeadComment(Base):
    __tablename__ = "lead_comments"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    author = Column(String(100), default="system")
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow)

    lead = relationship("Lead", back_populates="comments")


class TenantRequirement(Base):
    __tablename__ = "tenant_requirements"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, default=1)
    source = Column(String(100))          # telegram:Flatsandflatmates
    source_ref = Column(String(100))      # telegram message id
    city = Column(String(50))
    locality = Column(String(120))
    bhk = Column(String(10))
    budget = Column(Integer)             # max rent they're willing to pay
    gender_pref = Column(String(20))      # male, female, any, couple, family
    furnishing = Column(String(20))
    phone = Column(String(50))
    raw_text = Column(Text)
    posted_at = Column(DateTime)         # when the tenant posted
    first_seen = Column(DateTime, default=utcnow)
    last_seen = Column(DateTime, default=utcnow, onupdate=utcnow)
    dedupe_key = Column(String(120), index=True)
    status = Column(String(20), default="active")  # active, fulfilled, expired


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, default=1)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255))
    phone = Column(String(50))
    company_name = Column(String(255))
    created_at = Column(DateTime, default=utcnow)

    payments = relationship("Payment", back_populates="customer", cascade="all, delete-orphan")
    features = relationship("CustomerFeature", back_populates="customer", cascade="all, delete-orphan")
    issues = relationship("Issue", back_populates="customer", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="customer", cascade="all, delete-orphan")


class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, default=1)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    activity_type = Column(Enum(ActivityType), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    created_by = Column(String(100))
    activity_data = Column(JSON, default=dict)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    duration = Column(Integer)
    created_at = Column(DateTime, default=utcnow)

    lead = relationship("Lead", back_populates="activities")
    customer = relationship("Customer")
    user = relationship("User", back_populates="activities")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    amount = Column(Float, nullable=False)
    payment_type = Column(String(50))  # subscription, one_time, refund
    status = Column(String(30), default="pending")  # pending, completed, failed
    invoice_number = Column(String(50))
    payment_date = Column(DateTime)
    due_date = Column(DateTime)
    created_at = Column(DateTime, default=utcnow)

    customer = relationship("Customer", back_populates="payments")


class CustomerFeature(Base):
    __tablename__ = "customer_features"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    feature_name = Column(String(100), nullable=False)
    status = Column(String(30), default="active")
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    price = Column(Float)
    created_at = Column(DateTime, default=utcnow)

    customer = relationship("Customer", back_populates="features")


class Issue(Base):
    __tablename__ = "issues"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(Enum(IssueStatus), default=IssueStatus.open)
    priority = Column(Enum(IssuePriority), default=IssuePriority.medium)
    created_at = Column(DateTime, default=utcnow)
    resolved_at = Column(DateTime)

    customer = relationship("Customer", back_populates="issues")


class RuleCondition(Base):
    __tablename__ = "rule_conditions"

    id = Column(Integer, primary_key=True, index=True)
    rule_id = Column(Integer, ForeignKey("rules.id"), nullable=False)
    field = Column(String(100), nullable=False)  # e.g. "lead.status", "activity.type", "lead.score"
    operator = Column(String(20), nullable=False)  # equals, gt, gte, lt, lte, contains
    value = Column(String(255), nullable=False)  # compared as string; evaluator coerces
    priority = Column(Integer, default=0)

    rule = relationship("Rule", back_populates="conditions")


class RuleAction(Base):
    __tablename__ = "rule_actions"

    id = Column(Integer, primary_key=True, index=True)
    rule_id = Column(Integer, ForeignKey("rules.id"), nullable=False)
    action_type = Column(String(50), nullable=False)  # notify, assign
    target = Column(String(255))  # user_id, channel, etc.
    payload = Column(JSON, default=dict)  # extra data
    priority = Column(Integer, default=0)

    rule = relationship("Rule", back_populates="actions")


class Rule(Base):
    __tablename__ = "rules"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, default=1)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    conditions = relationship("RuleCondition", back_populates="rule", cascade="all, delete-orphan")
    actions = relationship("RuleAction", back_populates="rule", cascade="all, delete-orphan")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    rating = Column(Integer)  # 1-5
    comments = Column(Text)
    created_at = Column(DateTime, default=utcnow)

    customer = relationship("Customer", back_populates="feedback")


class RentalListing(Base):
    """One rental property seen by an ingest source. Facts only unless the owner consented."""
    __tablename__ = "rental_listings"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, default=1)

    source = Column(String(80), nullable=False)          # "telegram:<channel>" | "nobroker"
    source_ref = Column(String(120))                     # message id / portal listing id
    url = Column(Text)
    # url hash when a url exists, else phone|bhk|rent_bucket. UNIQUE = dedupe lives here, not in a sheet.
    dedupe_key = Column(String(120), nullable=False, unique=True, index=True)

    city = Column(String(80))
    locality = Column(String(120))
    project = Column(String(120))  # building / society / apartment name, separate from the area
    bhk = Column(String(20))
    rent = Column(Integer)
    deposit = Column(Integer)
    area_sqft = Column(Integer)
    property_type = Column(String(40))
    furnishing = Column(String(20), default="unspecified")   # furnished | semi | unfurnished | unspecified
    media_kind = Column(String(20))                          # photo | video | none
    media_path = Column(Text)                            # relative path or CDN url
    media_hash = Column(String(64))                          # sha256 of the bytes (dedupe)
    owner_name = Column(String(120))
    owner_phone = Column(String(20))
    posted_by = Column(String(20), default="unknown")     # owner | broker | unknown
    brokerage = Column(String(40))                        # None text, "None", "1 month", "15 days", "Applicable"

    # derived from raw_text at ingest; re-derivable any time, so never edited by hand
    listing_type = Column(String(20), default="flat")     # flat | flatmate | pg | room
    gender_pref = Column(String(20), default="unspecified")  # male | female | any | couple | family | unspecified

    raw_text = Column(Text)
    status = Column(String(20), default="active")         # active | dead | sold
    contact_ready = Column(Boolean, default=False)        # true only when phone verified + consented

    verified_at = Column(DateTime)
    consent_at = Column(DateTime)
    consent_text = Column(Text)
    last_exposed_at = Column(DateTime)                    # exposure cap: 3-5 tenants per 7 days

    first_seen = Column(DateTime, default=utcnow)
    last_seen = Column(DateTime, default=utcnow, onupdate=utcnow)
    posted_at = Column(DateTime)        # first time we saw this listing posted
    last_posted_at = Column(DateTime)  # most recent repost
    repost_count = Column(Integer, default=1)  # how many times this same property was posted
    available_from = Column(String(40))  # "Immediately", "20 December", parsed from text


class EmailDraft(Base):
    __tablename__ = "email_drafts"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, default=1)
    from_email = Column(String(255), nullable=False)
    to_email = Column(String(255), nullable=False)
    subject = Column(String(255), nullable=False)
    body_text = Column(Text)
    edited_body = Column(Text)
    classification = Column(String(50), default="finance")
    status = Column(String(20), default="pending")
    template_name = Column(String(50))
    original_inbound = Column(JSON, default=dict)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    sent_at = Column(DateTime)
    created_at = Column(DateTime, default=utcnow)

    approver = relationship("User")


class MetaAuditLog(Base):
    __tablename__ = "meta_audit_log"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String(80), nullable=False)
    endpoint = Column(String(120))
    status = Column(String(20), default="success")  # success | error
    details = Column(Text)
    created_at = Column(DateTime, default=utcnow)
