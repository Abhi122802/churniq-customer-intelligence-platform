"""Executive dashboard overview and deep churn/segment/CLV/ROI analytics endpoints."""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.domain_schemas import NBAEvaluateRequest, ROISimulationRequest
from app.services import analytics_service

router = APIRouter()


@router.get("/dashboard/overview")
def dashboard_overview(
    contract_type: Optional[str] = Query(default=None),
    internet_service: Optional[str] = Query(default=None),
    payment_method: Optional[str] = Query(default=None),
    tenure_min: Optional[int] = Query(default=None, ge=0),
    tenure_max: Optional[int] = Query(default=None, le=120),
    date_range: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    return analytics_service.get_dashboard_overview(
        db=db,
        contract_type=contract_type,
        internet_service=internet_service,
        payment_method=payment_method,
        tenure_min=tenure_min,
        tenure_max=tenure_max,
        date_range=date_range,
    )


@router.get("/analytics/churn")
def churn_analytics(db: Session = Depends(get_db)):
    return analytics_service.get_churn_deep_analytics(db=db)


@router.get("/analytics/segments")
def segments_analytics(db: Session = Depends(get_db)):
    return analytics_service.get_segments_and_customer_analytics(db=db)


@router.get("/analytics/clv")
def clv_analytics(db: Session = Depends(get_db)):
    return analytics_service.get_clv_analysis(db=db)


@router.post("/analytics/roi-simulator")
def roi_simulator(payload: ROISimulationRequest, db: Session = Depends(get_db)):
    return analytics_service.simulate_retention_roi(
        db=db,
        min_probability=payload.min_probability,
        discount_pct=payload.discount_pct,
        outreach_cost_inr=payload.outreach_cost_inr,
        retention_lift_pct=payload.retention_lift_pct,
        horizon_months=payload.horizon_months,
        contract_type=payload.contract_type,
        segment_name=payload.segment_name,
    )


@router.get("/nba/portfolio")
def nba_portfolio(
    action_code: Optional[str] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    clv_tier: Optional[str] = Query(default=None),
    contract_type: Optional[str] = Query(default=None),
    segment_name: Optional[str] = Query(default=None),
    max_campaign_cost_inr: Optional[float] = Query(default=None, ge=0.0),
    cost_multiplier: float = Query(default=1.0, ge=0.2, le=5.0),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return analytics_service.get_nba_portfolio(
        db=db,
        action_code=action_code,
        risk_category=risk_category,
        clv_tier=clv_tier,
        contract_type=contract_type,
        segment_name=segment_name,
        max_campaign_cost_inr=max_campaign_cost_inr,
        cost_multiplier=cost_multiplier,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.post("/nba/evaluate")
def nba_evaluate(payload: NBAEvaluateRequest):
    return analytics_service.evaluate_nba_what_if(payload.model_dump())
