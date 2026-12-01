"""Churn prediction, batch scoring, prediction history, and model performance endpoints."""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.domain_schemas import (
    BatchPredictRequest,
    PredictionOut,
    TelcoPredictInput,
    ThresholdAnalysisRequest,
)
from app.services import analytics_service

router = APIRouter()


@router.post("/predict", response_model=PredictionOut)
def predict_single(payload: TelcoPredictInput, db: Session = Depends(get_db)):
    return analytics_service.run_prediction_and_persist(db=db, payload=payload.model_dump())


@router.post("/predict/batch", response_model=List[PredictionOut])
def predict_batch(payload: BatchPredictRequest, db: Session = Depends(get_db)):
    records = [r.model_dump() for r in payload.records] if payload.records else None
    return analytics_service.run_batch_prediction(
        db=db,
        customer_ids=payload.customer_ids,
        records=records,
    )


@router.get("/predictions")
def list_predictions(
    risk_category: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return analytics_service.list_prediction_history(
        db=db,
        risk_category=risk_category,
        page=page,
        page_size=page_size,
    )


@router.get("/model/metrics")
def model_metrics(db: Session = Depends(get_db)):
    return analytics_service.get_model_performance_metrics(db=db)


@router.post("/model/threshold-analysis")
def threshold_and_calibration(payload: ThresholdAnalysisRequest):
    return analytics_service.analyze_threshold_and_calibration(
        fn_cost_inr=payload.fn_cost_inr,
        fp_cost_inr=payload.fp_cost_inr,
        retention_lift=payload.retention_lift,
        selected_threshold=payload.selected_threshold,
    )


@router.get("/model/monitoring")
def advanced_model_monitoring(
    scenario: str = Query(default="current_db"),
    db: Session = Depends(get_db),
):
    return analytics_service.get_advanced_model_monitoring(db=db, scenario=scenario)
