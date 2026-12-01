"""Pydantic v2 request and response schemas for the ChurnIQ API."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


# --- AUTH SCHEMAS ---
class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    user_id: str
    email: str
    full_name: str
    role: str
    is_active: bool

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- PREDICTION & SHAP SCHEMAS ---
class TelcoPredictInput(BaseModel):
    customer_id: Optional[str] = None
    gender: Literal["Male", "Female"] = "Female"
    SeniorCitizen: int = Field(default=0, ge=0, le=1)
    Partner: Literal["Yes", "No"] = "No"
    Dependents: Literal["Yes", "No"] = "No"
    tenure: int = Field(default=3, ge=0, le=120)
    PhoneService: Literal["Yes", "No"] = "Yes"
    MultipleLines: Literal["Yes", "No", "No phone service"] = "No"
    InternetService: Literal["DSL", "Fiber optic", "No"] = "Fiber optic"
    OnlineSecurity: Literal["Yes", "No", "No internet service"] = "No"
    OnlineBackup: Literal["Yes", "No", "No internet service"] = "No"
    DeviceProtection: Literal["Yes", "No", "No internet service"] = "No"
    TechSupport: Literal["Yes", "No", "No internet service"] = "No"
    StreamingTV: Literal["Yes", "No", "No internet service"] = "Yes"
    StreamingMovies: Literal["Yes", "No", "No internet service"] = "Yes"
    Contract: Literal["Month-to-month", "One year", "Two year"] = "Month-to-month"
    PaperlessBilling: Literal["Yes", "No"] = "Yes"
    PaymentMethod: Literal[
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)",
    ] = "Electronic check"
    MonthlyCharges: float = Field(default=89.5, ge=0.0, le=10000.0)
    TotalCharges: float = Field(default=268.5, ge=0.0, le=500000.0)


class BatchPredictRequest(BaseModel):
    customer_ids: Optional[List[str]] = None
    records: Optional[List[TelcoPredictInput]] = None


class ShapDriverOut(BaseModel):
    feature: str
    label: str
    value: Any
    shap_value: float
    direction: Literal["increases_risk", "decreases_risk"]


class PredictionOut(BaseModel):
    prediction_id: Optional[str] = None
    customer_id: str
    churn_probability: float
    risk_category: Literal["Low", "Medium", "High"]
    confidence_score: float
    monthly_revenue_at_risk: float
    monthly_charges: float
    segment_name: Optional[str] = None
    suggested_retention_focus: str
    suggested_action: str
    shap_drivers: List[ShapDriverOut]
    model_name: Optional[str] = None
    model_version: str
    calibration_brier_score: Optional[float] = None
    predicted_at: str


# --- CUSTOMER & CUSTOMER 360 SCHEMAS ---
class CustomerListItem(BaseModel):
    customer_id: str
    gender: str
    senior_citizen: bool
    partner: bool
    dependents: bool
    tenure_months: int
    tenure_band: str
    segment_name: Optional[str] = None
    contract_type: str
    internet_service: str
    payment_method: str
    monthly_charges: float
    total_charges: float
    service_count: int
    actual_churn: bool
    churn_probability: float
    risk_category: str
    monthly_revenue_at_risk: float
    suggested_focus: Optional[str] = None
    suggested_action: Optional[str] = None
    predicted_at: Optional[datetime] = None


class PaginatedCustomersResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[CustomerListItem]


class Customer360Response(BaseModel):
    profile: CustomerListItem
    services: Dict[str, Any]
    billing_summary: Dict[str, Any]
    latest_prediction: Optional[PredictionOut] = None
    next_best_action: Optional[Dict[str, Any]] = None
    prediction_history: List[Dict[str, Any]]
    campaign_assignments: List[Dict[str, Any]]


# --- RETENTION CAMPAIGN SCHEMAS ---
class CampaignCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=150)
    description: Optional[str] = None
    target_risk_tier: Literal["Low", "Medium", "High", "All"] = "High"
    offer_type: str = Field(..., min_length=2, max_length=100)
    status: Literal["Draft", "Active", "Paused", "Completed"] = "Active"
    budget_inr: float = Field(default=25000.0, ge=0.0)


class CampaignUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=150)
    description: Optional[str] = None
    status: Optional[Literal["Draft", "Active", "Paused", "Completed"]] = None
    offer_type: Optional[str] = None
    budget_inr: Optional[float] = Field(default=None, ge=0.0)


class CampaignAssignRequest(BaseModel):
    customer_ids: List[str] = Field(..., min_length=1)
    assigned_action: str = Field(..., min_length=3, max_length=160)


class CampaignOutcomeCreate(BaseModel):
    customer_id: str
    retained: bool
    response_status: Literal["Pending", "Contacted", "Accepted Offer", "Retained", "Churned", "Declined"] = "Retained"
    intervention_cost_inr: float = Field(default=150.0, ge=0.0)
    estimated_revenue_saved_inr: Optional[float] = Field(default=None, ge=0.0)
    notes: Optional[str] = None


class ROISimulationRequest(BaseModel):
    min_probability: float = Field(default=0.50, ge=0.05, le=0.95)
    discount_pct: float = Field(default=15.0, ge=0.0, le=60.0)
    outreach_cost_inr: float = Field(default=75.0, ge=0.0, le=5000.0)
    retention_lift_pct: float = Field(default=35.0, ge=1.0, le=95.0)
    horizon_months: int = Field(default=12, ge=3, le=36)
    contract_type: str = "All"
    segment_name: str = "All"


class ThresholdAnalysisRequest(BaseModel):
    fn_cost_inr: float = Field(default=2000.0, ge=50.0, le=100000.0)
    fp_cost_inr: float = Field(default=250.0, ge=1.0, le=50000.0)
    retention_lift: float = Field(default=0.35, ge=0.05, le=0.95)
    selected_threshold: float = Field(default=0.50, ge=0.05, le=0.95)


class NBAEvaluateRequest(BaseModel):
    customer_id: str = "SIM-NBA-001"
    churn_probability: float = Field(default=0.78, ge=0.0, le=1.0)
    monthly_charges: float = Field(default=95.0, ge=0.0, le=50000.0)
    total_charges: float = Field(default=2400.0, ge=0.0, le=500000.0)
    contract_type: Literal["Month-to-month", "One year", "Two year"] = "Month-to-month"
    segment_name: str = "High-Value At-Risk"
    top_driver_feature: str = "Contract"
    internet_service: Literal["Fiber optic", "DSL", "No"] = "Fiber optic"
    tech_support: Literal["Yes", "No", "No internet service"] = "No"
    online_security: Literal["Yes", "No", "No internet service"] = "No"
    max_campaign_cost_inr: Optional[float] = Field(default=None, ge=0.0)
    cost_multiplier: float = Field(default=1.0, ge=0.2, le=5.0)


