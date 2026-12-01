"""SQLAlchemy ORM models aligned with sql/schema.sql (PostgreSQL + SQLite compatible)."""
import uuid
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.core.database import Base

JSONType = JSONB().with_variant(JSON(), "sqlite")


class User(Base):
    __tablename__ = "users"

    user_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="analyst")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Customer(Base):
    __tablename__ = "customers"

    customer_id = Column(String(50), primary_key=True)
    gender = Column(String(20), nullable=False)
    senior_citizen = Column(Boolean, nullable=False, default=False)
    partner = Column(Boolean, nullable=False, default=False)
    dependents = Column(Boolean, nullable=False, default=False)
    tenure_months = Column(Integer, nullable=False, default=0, index=True)
    tenure_band = Column(String(20), nullable=False)
    segment_name = Column(String(60), nullable=True, index=True)
    actual_churn = Column(Boolean, nullable=False, default=False)
    signup_date = Column(Date, nullable=False, default=date.today)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    subscription = relationship("Subscription", back_populates="customer", uselist=False, cascade="all, delete-orphan")
    services = relationship("CustomerService", back_populates="customer", uselist=False, cascade="all, delete-orphan")
    billing_records = relationship("BillingRecord", back_populates="customer", cascade="all, delete-orphan")
    support_tickets = relationship("SupportTicket", back_populates="customer", cascade="all, delete-orphan")
    predictions = relationship("ChurnPrediction", back_populates="customer", cascade="all, delete-orphan")
    campaign_assignments = relationship("CampaignCustomer", back_populates="customer", cascade="all, delete-orphan")
    campaign_outcomes = relationship("CampaignOutcome", back_populates="customer", cascade="all, delete-orphan")


class Subscription(Base):
    __tablename__ = "subscriptions"

    subscription_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String(50), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True)
    contract_type = Column(String(30), nullable=False, index=True)
    paperless_billing = Column(Boolean, nullable=False, default=False)
    payment_method = Column(String(60), nullable=False, index=True)
    monthly_charges = Column(Float, nullable=False)
    total_charges = Column(Float, nullable=False, default=0.0)
    monthly_charge_band = Column(String(20), nullable=False)
    status = Column(String(20), nullable=False, default="Active")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    customer = relationship("Customer", back_populates="subscription")


class CustomerService(Base):
    __tablename__ = "customer_services"

    service_record_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String(50), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, unique=True)
    phone_service = Column(String(30), nullable=False)
    multiple_lines = Column(String(30), nullable=False)
    internet_service = Column(String(30), nullable=False, index=True)
    online_security = Column(String(30), nullable=False)
    online_backup = Column(String(30), nullable=False)
    device_protection = Column(String(30), nullable=False)
    tech_support = Column(String(30), nullable=False)
    streaming_tv = Column(String(30), nullable=False)
    streaming_movies = Column(String(30), nullable=False)
    service_count = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    customer = relationship("Customer", back_populates="services")


class BillingRecord(Base):
    __tablename__ = "billing_records"

    billing_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String(50), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True)
    billing_period = Column(Date, nullable=False)
    amount_inr = Column(Float, nullable=False)
    payment_method = Column(String(60), nullable=False)
    payment_status = Column(String(20), nullable=False, default="Paid")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="billing_records")


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    ticket_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String(50), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(80), nullable=False)
    priority = Column(String(20), nullable=False, default="Medium")
    status = Column(String(30), nullable=False, default="Open")
    subject = Column(String(255), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    customer = relationship("Customer", back_populates="support_tickets")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    model_version_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version_tag = Column(String(40), unique=True, nullable=False)
    algorithm = Column(String(60), nullable=False)
    accuracy = Column(Float, nullable=True)
    precision_score = Column(Float, nullable=True)
    recall_score = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    roc_auc = Column(Float, nullable=True)
    pr_auc = Column(Float, nullable=True)
    brier_score = Column(Float, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    metrics_payload = Column(JSONType, nullable=True)
    trained_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class ChurnPrediction(Base):
    __tablename__ = "churn_predictions"

    prediction_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String(50), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True)
    model_version = Column(String(40), nullable=False)
    churn_probability = Column(Float, nullable=False)
    risk_category = Column(String(15), nullable=False, index=True)
    confidence_score = Column(Float, nullable=False, default=0.0)
    monthly_revenue_at_risk = Column(Float, nullable=False, default=0.0)
    suggested_focus = Column(String(80), nullable=True)
    suggested_action = Column(String(255), nullable=True)
    shap_drivers = Column(JSONType, nullable=True)
    predicted_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    customer = relationship("Customer", back_populates="predictions")

    __table_args__ = (
        Index("idx_predictions_customer_ts", "customer_id", "predicted_at"),
    )


class RetentionCampaign(Base):
    __tablename__ = "retention_campaigns"

    campaign_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    target_risk_tier = Column(String(15), nullable=False, default="High")
    offer_type = Column(String(100), nullable=False)
    status = Column(String(30), nullable=False, default="Active")
    budget_inr = Column(Float, nullable=False, default=0.0)
    created_by = Column(String(120), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    assignments = relationship("CampaignCustomer", back_populates="campaign", cascade="all, delete-orphan")
    outcomes = relationship("CampaignOutcome", back_populates="campaign", cascade="all, delete-orphan")


class CampaignCustomer(Base):
    __tablename__ = "campaign_customers"

    assignment_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id = Column(String(36), ForeignKey("retention_campaigns.campaign_id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = Column(String(50), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_action = Column(String(160), nullable=False)
    response_status = Column(String(30), nullable=False, default="Pending")
    assigned_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    campaign = relationship("RetentionCampaign", back_populates="assignments")
    customer = relationship("Customer", back_populates="campaign_assignments")

    __table_args__ = (
        UniqueConstraint("campaign_id", "customer_id", name="uq_campaign_customer"),
    )


class CampaignOutcome(Base):
    __tablename__ = "campaign_outcomes"

    outcome_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id = Column(String(36), ForeignKey("retention_campaigns.campaign_id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = Column(String(50), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True)
    retained = Column(Boolean, nullable=False)
    intervention_cost_inr = Column(Float, nullable=False, default=0.0)
    estimated_revenue_saved_inr = Column(Float, nullable=False, default=0.0)
    notes = Column(Text, nullable=True)
    recorded_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    campaign = relationship("RetentionCampaign", back_populates="outcomes")
    customer = relationship("Customer", back_populates="campaign_outcomes")
