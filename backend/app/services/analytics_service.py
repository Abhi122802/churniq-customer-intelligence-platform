"""Core business analytics, prediction, segmentation, and campaign services."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, cast

import pandas as pd
from sqlalchemy import desc, func
from sqlalchemy.orm import Session, aliased

from app.core.config import settings
from app.models.domain import (
    BillingRecord,
    CampaignCustomer,
    CampaignOutcome,
    ChurnPrediction,
    Customer,
    CustomerService,
    ModelVersion,
    RetentionCampaign,
    Subscription,
)
from ml.evaluation.metrics import compute_classification_metrics, compute_threshold_sweep
from ml.explainability.shap_explainer import FEATURE_LABELS
from ml.inference.predictor import ChurnPredictorService
from ml.monitoring.drift_detector import (
    MONITORED_TELCO_CATEGORICAL_FEATURES,
    MONITORED_TELCO_NUMERIC_FEATURES,
    DataDriftDetector,
)
from ml.recommendations.next_best_action import NextBestActionEngine

_predictor_singleton: Optional[ChurnPredictorService] = None


def get_predictor_service() -> ChurnPredictorService:
    global _predictor_singleton
    if _predictor_singleton is None:
        _predictor_singleton = ChurnPredictorService(artifacts_dir=settings.ARTIFACTS_DIR)
    return _predictor_singleton


def _latest_predictions_subquery(db: Session):
    ranked = (
        db.query(
            ChurnPrediction.prediction_id.label("prediction_id"),
            func.row_number()
            .over(partition_by=ChurnPrediction.customer_id, order_by=ChurnPrediction.predicted_at.desc())
            .label("rn"),
        )
        .subquery()
    )
    return (
        db.query(ChurnPrediction)
        .join(ranked, (ChurnPrediction.prediction_id == ranked.c.prediction_id) & (ranked.c.rn == 1))
        .subquery()
    )


def _filtered_customer_rows(
    db: Session,
    contract_type: Optional[str] = None,
    internet_service: Optional[str] = None,
    payment_method: Optional[str] = None,
    tenure_min: Optional[int] = None,
    tenure_max: Optional[int] = None,
    date_range: Optional[str] = None,
):
    lp = _latest_predictions_subquery(db)
    lp_alias = aliased(ChurnPrediction, lp)
    query = (
        db.query(Customer, Subscription, CustomerService, lp_alias)
        .join(Subscription, Customer.customer_id == Subscription.customer_id)
        .join(CustomerService, Customer.customer_id == CustomerService.customer_id)
        .outerjoin(lp_alias, Customer.customer_id == lp_alias.customer_id)
    )
    if contract_type and contract_type != "All":
        query = query.filter(Subscription.contract_type == contract_type)
    if internet_service and internet_service != "All":
        query = query.filter(CustomerService.internet_service == internet_service)
    if payment_method and payment_method != "All":
        query = query.filter(Subscription.payment_method == payment_method)
    if tenure_min is not None:
        query = query.filter(Customer.tenure_months >= tenure_min)
    if tenure_max is not None:
        query = query.filter(Customer.tenure_months <= tenure_max)
    if date_range == "last_6m":
        query = query.filter(Customer.tenure_months <= 6)
    elif date_range == "last_12m":
        query = query.filter(Customer.tenure_months <= 12)
    elif date_range == "last_24m":
        query = query.filter(Customer.tenure_months <= 24)
    return query.all()


def get_dashboard_overview(
    db: Session,
    contract_type: Optional[str] = None,
    internet_service: Optional[str] = None,
    payment_method: Optional[str] = None,
    tenure_min: Optional[int] = None,
    tenure_max: Optional[int] = None,
    date_range: Optional[str] = None,
) -> Dict[str, Any]:
    rows = _filtered_customer_rows(
        db,
        contract_type=contract_type,
        internet_service=internet_service,
        payment_method=payment_method,
        tenure_min=tenure_min,
        tenure_max=tenure_max,
        date_range=date_range,
    )

    total = len(rows)
    if total == 0:
        return {
            "kpis": {
                "total_customers": 0,
                "active_customers": 0,
                "churned_customers": 0,
                "churn_rate": 0.0,
                "revenue_at_risk": 0.0,
                "high_risk_customers": 0,
                "total_monthly_revenue": 0.0,
            },
            "monthly_churn_trend": [],
            "churn_by_contract": [],
            "revenue_at_risk_by_segment": [],
            "risk_distribution": [],
            "churn_by_payment_method": [],
        }

    churned = sum(1 for c, _, _, _ in rows if c.actual_churn)
    active = total - churned
    total_monthly_rev = sum(float(s.monthly_charges) for _, s, _, _ in rows)
    rev_at_risk = sum(float(lp_row.monthly_revenue_at_risk or 0.0) for _, _, _, lp_row in rows)
    high_risk = sum(1 for _, _, _, lp_row in rows if lp_row and lp_row.risk_category == "High")

    # Tenure Cohort Trend (chronological lifecycle buckets representing acquisition cohorts)
    cohort_buckets = [
        ("0-6m", 0, 6),
        ("7-12m", 7, 12),
        ("13-24m", 13, 24),
        ("25-36m", 25, 36),
        ("37-48m", 37, 48),
        ("49-60m", 49, 60),
        ("61-72m", 61, 1000),
    ]
    trend_data = []
    for label, lo, hi in cohort_buckets:
        grp = [r for r in rows if lo <= r[0].tenure_months <= hi]
        if not grp:
            continue
        c_rate = sum(1 for c, _, _, _ in grp if c.actual_churn) / len(grp)
        pred_rate = sum(float(lp_r.churn_probability or 0.0) for _, _, _, lp_r in grp) / len(grp)
        trend_data.append(
            {
                "cohort": label,
                "customers": len(grp),
                "actual_churn_rate": round(c_rate * 100, 1),
                "predicted_churn_rate": round(pred_rate * 100, 1),
            }
        )

    # Churn by Contract Type
    contract_groups: Dict[str, List[Any]] = {}
    payment_groups: Dict[str, List[Any]] = {}
    segment_groups: Dict[str, List[Any]] = {}
    risk_counts = {"Low": 0, "Medium": 0, "High": 0}

    for c, s, _cs, lp_r in rows:
        contract_groups.setdefault(s.contract_type, []).append((c, s, lp_r))
        payment_groups.setdefault(s.payment_method, []).append((c, s, lp_r))
        seg_name = c.segment_name or "Core Subscribers"
        segment_groups.setdefault(seg_name, []).append((c, s, lp_r))
        risk_cat = lp_r.risk_category if lp_r else "Low"
        risk_counts[risk_cat] = risk_counts.get(risk_cat, 0) + 1

    churn_by_contract = [
        {
            "contract_type": k,
            "customers": len(v),
            "churned": sum(1 for c, _, _ in v if c.actual_churn),
            "churn_rate": round(sum(1 for c, _, _ in v if c.actual_churn) / len(v) * 100, 1),
            "revenue_at_risk": round(sum(float(lp_r.monthly_revenue_at_risk or 0.0) for _, _, lp_r in v), 2),
        }
        for k, v in sorted(contract_groups.items(), key=lambda kv: sum(1 for c, _, _ in kv[1] if c.actual_churn) / len(kv[1]), reverse=True)
    ]

    revenue_at_risk_by_segment = [
        {
            "segment": k,
            "customers": len(v),
            "monthly_revenue": round(sum(float(s.monthly_charges) for _, s, _ in v), 2),
            "revenue_at_risk": round(sum(float(lp_r.monthly_revenue_at_risk or 0.0) for _, _, lp_r in v), 2),
            "churn_rate": round(sum(1 for c, _, _ in v if c.actual_churn) / len(v) * 100, 1),
        }
        for k, v in sorted(
            segment_groups.items(),
            key=lambda kv: sum(float(lp_r.monthly_revenue_at_risk or 0.0) for _, _, lp_r in kv[1]),
            reverse=True,
        )
    ]

    risk_distribution = [
        {"risk": tier, "count": cnt, "percentage": round(cnt / total * 100, 1)}
        for tier, cnt in [("High", risk_counts["High"]), ("Medium", risk_counts["Medium"]), ("Low", risk_counts["Low"])]
    ]

    churn_by_payment_method = [
        {
            "payment_method": k,
            "customers": len(v),
            "churn_rate": round(sum(1 for c, _, _ in v if c.actual_churn) / len(v) * 100, 1),
            "avg_monthly_charges": round(sum(float(s.monthly_charges) for _, s, _ in v) / len(v), 2),
        }
        for k, v in sorted(payment_groups.items(), key=lambda kv: sum(1 for c, _, _ in kv[1] if c.actual_churn) / len(kv[1]), reverse=True)
    ]

    return {
        "kpis": {
            "total_customers": total,
            "active_customers": active,
            "churned_customers": churned,
            "churn_rate": round(churned / total * 100, 2),
            "revenue_at_risk": round(rev_at_risk, 2),
            "high_risk_customers": high_risk,
            "total_monthly_revenue": round(total_monthly_rev, 2),
        },
        "monthly_churn_trend": trend_data,
        "churn_by_contract": churn_by_contract,
        "revenue_at_risk_by_segment": revenue_at_risk_by_segment,
        "risk_distribution": risk_distribution,
        "churn_by_payment_method": churn_by_payment_method,
    }


def list_customers(
    db: Session,
    search: Optional[str] = None,
    risk_category: Optional[str] = None,
    contract_type: Optional[str] = None,
    segment_name: Optional[str] = None,
    sort_by: str = "churn_probability",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 25,
) -> Dict[str, Any]:
    lp = _latest_predictions_subquery(db)
    lp_alias = aliased(ChurnPrediction, lp)
    query = (
        db.query(Customer, Subscription, CustomerService, lp_alias)
        .join(Subscription, Customer.customer_id == Subscription.customer_id)
        .join(CustomerService, Customer.customer_id == CustomerService.customer_id)
        .outerjoin(lp_alias, Customer.customer_id == lp_alias.customer_id)
    )

    if search:
        like_term = f"%{search.strip()}%"
        query = query.filter(
            Customer.customer_id.ilike(like_term)
            | Subscription.contract_type.ilike(like_term)
            | Subscription.payment_method.ilike(like_term)
            | Customer.segment_name.ilike(like_term)
        )
    if risk_category and risk_category != "All":
        query = query.filter(lp_alias.risk_category == risk_category)
    if contract_type and contract_type != "All":
        query = query.filter(Subscription.contract_type == contract_type)
    if segment_name and segment_name != "All":
        query = query.filter(Customer.segment_name == segment_name)

    sort_col_map = {
        "churn_probability": lp_alias.churn_probability,
        "monthly_charges": Subscription.monthly_charges,
        "monthly_revenue_at_risk": lp_alias.monthly_revenue_at_risk,
        "tenure_months": Customer.tenure_months,
        "customer_id": Customer.customer_id,
    }
    sort_col = sort_col_map.get(sort_by, lp_alias.churn_probability)
    query = query.order_by(desc(sort_col) if sort_order == "desc" else sort_col.asc())

    total = query.count()
    offset = max(0, (page - 1) * page_size)
    rows = query.offset(offset).limit(page_size).all()

    items = []
    for c, s, cs, lp_r in rows:
        items.append(
            {
                "customer_id": c.customer_id,
                "gender": c.gender,
                "senior_citizen": bool(c.senior_citizen),
                "partner": bool(c.partner),
                "dependents": bool(c.dependents),
                "tenure_months": c.tenure_months,
                "tenure_band": c.tenure_band,
                "segment_name": c.segment_name,
                "contract_type": s.contract_type,
                "internet_service": cs.internet_service,
                "payment_method": s.payment_method,
                "monthly_charges": round(float(s.monthly_charges), 2),
                "total_charges": round(float(s.total_charges), 2),
                "service_count": cs.service_count,
                "actual_churn": bool(c.actual_churn),
                "churn_probability": round(float(lp_r.churn_probability), 4) if lp_r else 0.0,
                "risk_category": lp_r.risk_category if lp_r else "Low",
                "monthly_revenue_at_risk": round(float(lp_r.monthly_revenue_at_risk), 2) if lp_r else 0.0,
                "suggested_focus": lp_r.suggested_focus if lp_r else None,
                "suggested_action": lp_r.suggested_action if lp_r else None,
                "predicted_at": lp_r.predicted_at if lp_r else None,
            }
        )

    return {"total": total, "page": page, "page_size": page_size, "items": items}


def get_customer_360(db: Session, customer_id: str) -> Optional[Dict[str, Any]]:
    c = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not c:
        return None
    s = db.query(Subscription).filter(Subscription.customer_id == customer_id).first()
    cs = db.query(CustomerService).filter(CustomerService.customer_id == customer_id).first()
    preds = (
        db.query(ChurnPrediction)
        .filter(ChurnPrediction.customer_id == customer_id)
        .order_by(ChurnPrediction.predicted_at.desc())
        .all()
    )
    billings = (
        db.query(BillingRecord)
        .filter(BillingRecord.customer_id == customer_id)
        .order_by(BillingRecord.billing_period.desc())
        .limit(6)
        .all()
    )
    assignments = (
        db.query(CampaignCustomer, RetentionCampaign)
        .join(RetentionCampaign, CampaignCustomer.campaign_id == RetentionCampaign.campaign_id)
        .filter(CampaignCustomer.customer_id == customer_id)
        .order_by(CampaignCustomer.assigned_at.desc())
        .all()
    )

    latest_p = preds[0] if preds else None
    profile = {
        "customer_id": c.customer_id,
        "gender": c.gender,
        "senior_citizen": bool(c.senior_citizen),
        "partner": bool(c.partner),
        "dependents": bool(c.dependents),
        "tenure_months": c.tenure_months,
        "tenure_band": c.tenure_band,
        "segment_name": c.segment_name,
        "contract_type": s.contract_type if s else "Month-to-month",
        "internet_service": cs.internet_service if cs else "No",
        "payment_method": s.payment_method if s else "Electronic check",
        "monthly_charges": round(float(s.monthly_charges), 2) if s else 0.0,
        "total_charges": round(float(s.total_charges), 2) if s else 0.0,
        "service_count": cs.service_count if cs else 0,
        "actual_churn": bool(c.actual_churn),
        "churn_probability": round(float(latest_p.churn_probability), 4) if latest_p else 0.0,
        "risk_category": latest_p.risk_category if latest_p else "Low",
        "monthly_revenue_at_risk": round(float(latest_p.monthly_revenue_at_risk), 2) if latest_p else 0.0,
        "suggested_focus": latest_p.suggested_focus if latest_p else None,
        "suggested_action": latest_p.suggested_action if latest_p else None,
        "predicted_at": latest_p.predicted_at if latest_p else None,
    }

    services_dict = (
        {
            "phone_service": cs.phone_service,
            "multiple_lines": cs.multiple_lines,
            "internet_service": cs.internet_service,
            "online_security": cs.online_security,
            "online_backup": cs.online_backup,
            "device_protection": cs.device_protection,
            "tech_support": cs.tech_support,
            "streaming_tv": cs.streaming_tv,
            "streaming_movies": cs.streaming_movies,
            "service_count": cs.service_count,
        }
        if cs
        else {}
    )

    latest_pred_out = (
        {
            "prediction_id": latest_p.prediction_id,
            "customer_id": latest_p.customer_id,
            "churn_probability": round(float(latest_p.churn_probability), 4),
            "risk_category": latest_p.risk_category,
            "confidence_score": round(float(latest_p.confidence_score), 4),
            "monthly_revenue_at_risk": round(float(latest_p.monthly_revenue_at_risk), 2),
            "monthly_charges": round(float(s.monthly_charges), 2) if s else 0.0,
            "segment_name": c.segment_name,
            "suggested_retention_focus": latest_p.suggested_focus or "Contract",
            "suggested_action": latest_p.suggested_action or "Retention Outreach",
            "shap_drivers": latest_p.shap_drivers or [],
            "model_name": None,
            "model_version": latest_p.model_version,
            "calibration_brier_score": None,
            "predicted_at": latest_p.predicted_at.isoformat(),
        }
        if latest_p
        else None
    )

    nba_engine = NextBestActionEngine()
    nba_rec = nba_engine.recommend(
        customer_id=c.customer_id,
        churn_probability=float(latest_p.churn_probability) if latest_p else 0.25,
        monthly_charges=float(s.monthly_charges) if s else 0.0,
        total_charges=float(s.total_charges) if s else 0.0,
        contract_type=s.contract_type if s else "Month-to-month",
        segment_name=c.segment_name or "Core Subscribers",
        shap_drivers=latest_p.shap_drivers if latest_p else [],
        internet_service=cs.internet_service if cs else "Fiber optic",
        tech_support=cs.tech_support if cs else "No",
        online_security=cs.online_security if cs else "No",
    )

    return {
        "profile": profile,
        "services": services_dict,
        "billing_summary": {
            "paperless_billing": bool(s.paperless_billing) if s else False,
            "payment_method": s.payment_method if s else "",
            "monthly_charges": round(float(s.monthly_charges), 2) if s else 0.0,
            "total_charges": round(float(s.total_charges), 2) if s else 0.0,
            "estimated_12m_clv": round(
                float(s.total_charges) + float(s.monthly_charges) * 12 * (1.0 - (float(latest_p.churn_probability) if latest_p else 0.25)),
                2,
            )
            if s
            else 0.0,
            "recent_records": [
                {
                    "billing_id": b.billing_id,
                    "billing_period": b.billing_period.isoformat(),
                    "amount_inr": round(float(b.amount_inr), 2),
                    "payment_status": b.payment_status,
                }
                for b in billings
            ],
        },
        "latest_prediction": latest_pred_out,
        "next_best_action": nba_rec,
        "prediction_history": [
            {
                "prediction_id": p.prediction_id,
                "churn_probability": round(float(p.churn_probability), 4),
                "risk_category": p.risk_category,
                "model_version": p.model_version,
                "suggested_focus": p.suggested_focus,
                "predicted_at": p.predicted_at.isoformat(),
            }
            for p in preds
        ],
        "campaign_assignments": [
            {
                "assignment_id": cc.assignment_id,
                "campaign_id": rc.campaign_id,
                "campaign_name": rc.name,
                "offer_type": rc.offer_type,
                "assigned_action": cc.assigned_action,
                "response_status": cc.response_status,
                "assigned_at": cc.assigned_at.isoformat(),
            }
            for cc, rc in assignments
        ],
    }


def _customer_orm_to_telco_dict(c: Customer, s: Subscription, cs: CustomerService) -> Dict[str, Any]:
    return {
        "customerID": c.customer_id,
        "gender": c.gender,
        "SeniorCitizen": 1 if c.senior_citizen else 0,
        "Partner": "Yes" if c.partner else "No",
        "Dependents": "Yes" if c.dependents else "No",
        "tenure": int(c.tenure_months),
        "PhoneService": cs.phone_service,
        "MultipleLines": cs.multiple_lines,
        "InternetService": cs.internet_service,
        "OnlineSecurity": cs.online_security,
        "OnlineBackup": cs.online_backup,
        "DeviceProtection": cs.device_protection,
        "TechSupport": cs.tech_support,
        "StreamingTV": cs.streaming_tv,
        "StreamingMovies": cs.streaming_movies,
        "Contract": s.contract_type,
        "PaperlessBilling": "Yes" if s.paperless_billing else "No",
        "PaymentMethod": s.payment_method,
        "MonthlyCharges": float(s.monthly_charges),
        "TotalCharges": float(s.total_charges),
    }


def run_prediction_and_persist(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
    predictor = get_predictor_service()
    customer_id = payload.get("customer_id")

    record = dict(payload)
    existing_customer = None
    if customer_id:
        existing_customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
        if existing_customer and "Contract" not in payload:
            s = db.query(Subscription).filter(Subscription.customer_id == customer_id).first()
            cs = db.query(CustomerService).filter(CustomerService.customer_id == customer_id).first()
            if s and cs:
                record = _customer_orm_to_telco_dict(existing_customer, s, cs)

    result = predictor.predict_one(record, top_k_shap=6)
    pred_id = str(uuid.uuid4())
    result["prediction_id"] = pred_id

    if existing_customer is not None:
        db.add(
            ChurnPrediction(
                prediction_id=pred_id,
                customer_id=existing_customer.customer_id,
                model_version=result["model_version"],
                churn_probability=result["churn_probability"],
                risk_category=result["risk_category"],
                confidence_score=result["confidence_score"],
                monthly_revenue_at_risk=result["monthly_revenue_at_risk"],
                suggested_focus=result["suggested_retention_focus"],
                suggested_action=result["suggested_action"],
                shap_drivers=result["shap_drivers"],
                predicted_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
        )
        db.commit()

    return result


def run_batch_prediction(
    db: Session,
    customer_ids: Optional[List[str]] = None,
    records: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    predictor = get_predictor_service()
    inputs: List[Dict[str, Any]] = []
    persist_ids: set[str] = set()

    if customer_ids:
        rows = (
            db.query(Customer, Subscription, CustomerService)
            .join(Subscription, Customer.customer_id == Subscription.customer_id)
            .join(CustomerService, Customer.customer_id == CustomerService.customer_id)
            .filter(Customer.customer_id.in_(customer_ids))
            .all()
        )
        for c, s, cs in rows:
            inputs.append(_customer_orm_to_telco_dict(c, s, cs))
            persist_ids.add(c.customer_id)
    elif records:
        inputs = list(records)
        cand_ids = [str(r.get("customer_id") or r.get("customerID") or "") for r in inputs]
        existing = db.query(Customer.customer_id).filter(Customer.customer_id.in_(cand_ids)).all()
        persist_ids = {row[0] for row in existing}

    if not inputs:
        return []

    results = predictor.predict_batch(inputs, top_k_shap=5)
    now_dt = datetime.now(timezone.utc).replace(tzinfo=None)

    for res in results:
        pred_id = str(uuid.uuid4())
        res["prediction_id"] = pred_id
        if res["customer_id"] in persist_ids:
            db.add(
                ChurnPrediction(
                    prediction_id=pred_id,
                    customer_id=res["customer_id"],
                    model_version=res["model_version"],
                    churn_probability=res["churn_probability"],
                    risk_category=res["risk_category"],
                    confidence_score=res["confidence_score"],
                    monthly_revenue_at_risk=res["monthly_revenue_at_risk"],
                    suggested_focus=res["suggested_retention_focus"],
                    suggested_action=res["suggested_action"],
                    shap_drivers=res["shap_drivers"],
                    predicted_at=now_dt,
                )
            )
    if persist_ids:
        db.commit()
    return results


def list_prediction_history(
    db: Session,
    risk_category: Optional[str] = None,
    page: int = 1,
    page_size: int = 25,
) -> Dict[str, Any]:
    query = db.query(ChurnPrediction)
    if risk_category and risk_category != "All":
        query = query.filter(ChurnPrediction.risk_category == risk_category)
    query = query.order_by(ChurnPrediction.predicted_at.desc())

    total = query.count()
    rows = query.offset(max(0, (page - 1) * page_size)).limit(page_size).all()
    items = [
        {
            "prediction_id": r.prediction_id,
            "customer_id": r.customer_id,
            "model_version": r.model_version,
            "churn_probability": round(float(r.churn_probability), 4),
            "risk_category": r.risk_category,
            "confidence_score": round(float(r.confidence_score), 4),
            "monthly_revenue_at_risk": round(float(r.monthly_revenue_at_risk), 2),
            "suggested_focus": r.suggested_focus,
            "suggested_action": r.suggested_action,
            "shap_drivers": r.shap_drivers or [],
            "predicted_at": r.predicted_at.isoformat(),
        }
        for r in rows
    ]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


def get_churn_deep_analytics(db: Session) -> Dict[str, Any]:
    rows = _filtered_customer_rows(db)
    if not rows:
        return {}

    def _agg(group_fn):
        buckets: Dict[str, List[Any]] = {}
        for item in rows:
            key = group_fn(*item)
            buckets.setdefault(key, []).append(item)
        out = []
        for k, v in buckets.items():
            churned = sum(1 for c, _, _, _ in v if c.actual_churn)
            avg_prob = sum(float(lp_r.churn_probability or 0.0) for _, _, _, lp_r in v) / len(v)
            out.append(
                {
                    "category": k,
                    "customers": len(v),
                    "churned": churned,
                    "churn_rate": round(churned / len(v) * 100, 1),
                    "avg_predicted_prob": round(avg_prob * 100, 1),
                    "avg_monthly_charges": round(sum(float(s.monthly_charges) for _, s, _, _ in v) / len(v), 2),
                }
            )
        return out

    tenure_order = ["0-6m", "6-12m", "12-24m", "24-48m", "48m+"]
    by_tenure = sorted(_agg(lambda c, s, cs, lp: c.tenure_band), key=lambda x: tenure_order.index(x["category"]) if x["category"] in tenure_order else 99)
    by_contract = sorted(_agg(lambda c, s, cs, lp: s.contract_type), key=lambda x: x["churn_rate"], reverse=True)
    charge_order = ["Budget", "Standard", "Plus", "Premium"]
    by_charges = sorted(_agg(lambda c, s, cs, lp: s.monthly_charge_band), key=lambda x: charge_order.index(x["category"]) if x["category"] in charge_order else 99)
    by_payment = sorted(_agg(lambda c, s, cs, lp: s.payment_method), key=lambda x: x["churn_rate"], reverse=True)
    by_internet = sorted(_agg(lambda c, s, cs, lp: cs.internet_service), key=lambda x: x["churn_rate"], reverse=True)
    by_tech_support = sorted(_agg(lambda c, s, cs, lp: f"TechSupport: {cs.tech_support}"), key=lambda x: x["churn_rate"], reverse=True)
    by_security = sorted(_agg(lambda c, s, cs, lp: f"OnlineSecurity: {cs.online_security}"), key=lambda x: x["churn_rate"], reverse=True)

    return {
        "by_tenure": by_tenure,
        "by_contract": by_contract,
        "by_monthly_charges": by_charges,
        "by_payment_method": by_payment,
        "by_internet_service": by_internet,
        "by_service_addons": by_tech_support + by_security,
    }


def get_segments_and_customer_analytics(db: Session) -> Dict[str, Any]:
    rows = _filtered_customer_rows(db)
    report = _load_model_report()
    seg_meta = report.get("segmentation", {})

    if not rows:
        return {"segmentation": seg_meta}

    # Tenure distribution histogram (6-month bins)
    tenure_bins = [(0, 6, "0-6m"), (7, 12, "7-12m"), (13, 24, "13-24m"), (25, 36, "25-36m"), (37, 48, "37-48m"), (49, 60, "49-60m"), (61, 100, "61-72m")]
    tenure_dist = []
    for lo, hi, lbl in tenure_bins:
        grp = [r for r in rows if lo <= r[0].tenure_months <= hi]
        tenure_dist.append(
            {
                "bin": lbl,
                "retained": sum(1 for c, _, _, _ in grp if not c.actual_churn),
                "churned": sum(1 for c, _, _, _ in grp if c.actual_churn),
                "retention_rate": round(sum(1 for c, _, _, _ in grp if not c.actual_churn) / max(1, len(grp)) * 100, 1),
            }
        )

    # Monthly charges distribution
    charge_bins = [(0, 35, "₹0-35"), (35.01, 55, "₹35-55"), (55.01, 75, "₹55-75"), (75.01, 95, "₹75-95"), (95.01, 1000, "₹95+")]
    charges_dist = []
    for lo, hi, lbl in charge_bins:
        grp = [r for r in rows if lo <= float(r[1].monthly_charges) <= hi]
        charges_dist.append(
            {
                "band": lbl,
                "customers": len(grp),
                "churn_rate": round(sum(1 for c, _, _, _ in grp if c.actual_churn) / max(1, len(grp)) * 100, 1),
            }
        )

    # Contract distribution & CLV estimates
    contract_dist = []
    contract_map: Dict[str, List[Any]] = {}
    payment_map: Dict[str, List[Any]] = {}
    segment_clv_map: Dict[str, List[float]] = {}

    for c, s, _cs, lp_r in rows:
        contract_map.setdefault(s.contract_type, []).append((c, s, lp_r))
        payment_map.setdefault(s.payment_method, []).append((c, s, lp_r))
        prob = float(lp_r.churn_probability) if lp_r else 0.25
        clv = float(s.total_charges) + float(s.monthly_charges) * 12.0 * (1.0 - prob)
        segment_clv_map.setdefault(c.segment_name or "Core Subscribers", []).append(clv)

    for k, v in contract_map.items():
        contract_dist.append(
            {
                "contract_type": k,
                "customers": len(v),
                "share_pct": round(len(v) / len(rows) * 100, 1),
                "avg_monthly_charges": round(sum(float(s.monthly_charges) for _, s, _ in v) / len(v), 2),
            }
        )

    payment_behavior = [
        {
            "payment_method": k,
            "customers": len(v),
            "auto_pay": "automatic" in k.lower(),
            "avg_tenure": round(sum(c.tenure_months for c, _, _ in v) / len(v), 1),
            "avg_monthly_charges": round(sum(float(s.monthly_charges) for _, s, _ in v) / len(v), 2),
            "churn_rate": round(sum(1 for c, _, _ in v if c.actual_churn) / len(v) * 100, 1),
        }
        for k, v in payment_map.items()
    ]

    clv_by_segment = [
        {
            "segment": k,
            "customers": len(vals),
            "avg_clv_inr": round(sum(vals) / len(vals), 2),
            "total_clv_inr": round(sum(vals), 2),
        }
        for k, vals in sorted(segment_clv_map.items(), key=lambda kv: sum(kv[1]) / len(kv[1]), reverse=True)
    ]

    return {
        "segmentation": seg_meta,
        "tenure_distribution": tenure_dist,
        "monthly_charges_distribution": charges_dist,
        "contract_distribution": contract_dist,
        "retention_cohorts": tenure_dist,
        "payment_behavior": payment_behavior,
        "clv_estimates": clv_by_segment,
    }


def list_campaigns(db: Session) -> List[Dict[str, Any]]:
    campaigns = db.query(RetentionCampaign).order_by(RetentionCampaign.created_at.desc()).all()
    results: List[Dict[str, Any]] = []
    for camp in campaigns:
        assignments = (
            db.query(CampaignCustomer, Customer, Subscription)
            .join(Customer, CampaignCustomer.customer_id == Customer.customer_id)
            .join(Subscription, Customer.customer_id == Subscription.customer_id)
            .filter(CampaignCustomer.campaign_id == camp.campaign_id)
            .order_by(CampaignCustomer.assigned_at.desc())
            .all()
        )
        outcomes = db.query(CampaignOutcome).filter(CampaignOutcome.campaign_id == camp.campaign_id).all()
        retained_cnt = sum(1 for o in outcomes if o.retained)
        eval_cnt = len(outcomes)
        rev_saved = sum(float(o.estimated_revenue_saved_inr) for o in outcomes)
        cost_spent = sum(float(o.intervention_cost_inr) for o in outcomes)

        results.append(
            {
                "campaign_id": camp.campaign_id,
                "name": camp.name,
                "description": camp.description,
                "target_risk_tier": camp.target_risk_tier,
                "offer_type": camp.offer_type,
                "status": camp.status,
                "budget_inr": round(float(camp.budget_inr), 2),
                "created_by": camp.created_by,
                "created_at": camp.created_at.isoformat(),
                "assigned_count": len(assignments),
                "outcomes_recorded": eval_cnt,
                "retained_count": retained_cnt,
                "retention_rate_pct": round(retained_cnt / eval_cnt * 100, 1) if eval_cnt > 0 else 0.0,
                "intervention_cost_inr": round(cost_spent, 2),
                "estimated_revenue_saved_inr": round(rev_saved, 2),
                "assigned_customers": [
                    {
                        "assignment_id": cc.assignment_id,
                        "customer_id": c.customer_id,
                        "assigned_action": cc.assigned_action,
                        "response_status": cc.response_status,
                        "monthly_charges": round(float(s.monthly_charges), 2),
                        "contract_type": s.contract_type,
                        "assigned_at": cc.assigned_at.isoformat(),
                    }
                    for cc, c, s in assignments
                ],
            }
        )
    return results


def _load_model_report() -> Dict[str, Any]:
    report_path = Path(settings.ARTIFACTS_DIR) / "model_report.json"
    if not report_path.exists():
        return {}
    with open(report_path, "r", encoding="utf-8") as f:
        return cast(Dict[str, Any], json.load(f))


def get_model_performance_metrics(db: Session) -> Dict[str, Any]:
    report = _load_model_report()
    versions = db.query(ModelVersion).order_by(ModelVersion.trained_at.desc()).all()
    if versions:
        report["db_version_history"] = [
            {
                "version": v.version_tag,
                "algorithm": v.algorithm,
                "accuracy": v.accuracy,
                "precision": v.precision_score,
                "recall": v.recall_score,
                "f1_score": v.f1_score,
                "roc_auc": v.roc_auc,
                "pr_auc": v.pr_auc,
                "brier_score": v.brier_score,
                "status": "Production" if v.is_active else "Archived",
                "trained_at": v.trained_at.isoformat(),
            }
            for v in versions
        ]

    # Live drift check if baseline parquet exists
    baseline_path = Path(settings.ARTIFACTS_DIR) / "drift_baseline.parquet"
    if baseline_path.exists():
        rows = db.query(Customer, Subscription, CustomerService).join(Subscription).join(CustomerService).limit(1200).all()
        if rows:
            curr_df = pd.DataFrame(
                [
                    {
                        "tenure": c.tenure_months,
                        "MonthlyCharges": s.monthly_charges,
                        "TotalCharges": s.total_charges,
                        "service_count": cs.service_count,
                        "avg_monthly_spend": (s.total_charges / c.tenure_months) if c.tenure_months > 0 else s.monthly_charges,
                    }
                    for c, s, cs in rows
                ]
            )
            ref_df = pd.read_parquet(baseline_path)
            detector = DataDriftDetector()
            report["live_drift_report"] = detector.detect_feature_drift(ref_df, curr_df, MONITORED_TELCO_NUMERIC_FEATURES)

    return report


def simulate_retention_roi(
    db: Session,
    min_probability: float = 0.50,
    discount_pct: float = 15.0,
    outreach_cost_inr: float = 75.0,
    retention_lift_pct: float = 35.0,
    horizon_months: int = 12,
    contract_type: str = "All",
    segment_name: str = "All",
) -> Dict[str, Any]:
    """Simulate net retention savings, intervention spend, and ROI across scored customers."""
    rows = _filtered_customer_rows(
        db,
        contract_type=contract_type if contract_type != "All" else None,
    )
    if segment_name and segment_name != "All":
        rows = [r for r in rows if (r[0].segment_name or "Core Subscribers") == segment_name]

    lift = retention_lift_pct / 100.0
    disc = discount_pct / 100.0

    def _eval_cutoff(cutoff: float) -> Dict[str, Any]:
        targeted = [r for r in rows if r[3] and float(r[3].churn_probability) >= cutoff]
        t_count = len(targeted)
        exp_churners = sum(float(r[3].churn_probability) for r in targeted)
        exp_retained = exp_churners * lift
        baseline_loss = sum(float(r[3].churn_probability) * float(r[1].monthly_charges) * horizon_months for r in targeted)
        gross_saved = baseline_loss * lift
        discount_cost = sum(
            float(r[3].churn_probability) * lift * float(r[1].monthly_charges) * disc * horizon_months
            for r in targeted
        )
        outreach_spend = t_count * outreach_cost_inr
        total_cost = discount_cost + outreach_spend
        net_savings = gross_saved - total_cost
        roi_pct = (net_savings / total_cost * 100.0) if total_cost > 0 else 0.0
        return {
            "threshold": round(cutoff, 2),
            "targeted_customers": t_count,
            "expected_churners": round(exp_churners, 1),
            "expected_retained": round(exp_retained, 1),
            "baseline_loss_inr": round(baseline_loss, 2),
            "gross_revenue_saved_inr": round(gross_saved, 2),
            "discount_cost_inr": round(discount_cost, 2),
            "outreach_cost_inr": round(outreach_spend, 2),
            "total_intervention_cost_inr": round(total_cost, 2),
            "net_savings_inr": round(net_savings, 2),
            "roi_pct": round(roi_pct, 1),
        }

    selected_summary = _eval_cutoff(min_probability)

    # Break-even lift %: minimum lift where gross_saved - discount_cost == outreach_spend
    targeted_rows = [r for r in rows if r[3] and float(r[3].churn_probability) >= min_probability]
    total_at_risk_horizon = sum(
        float(r[3].churn_probability) * float(r[1].monthly_charges) * horizon_months for r in targeted_rows
    )
    outreach_total = len(targeted_rows) * outreach_cost_inr
    net_per_unit_lift = total_at_risk_horizon * (1.0 - disc)
    breakeven_lift_pct = (outreach_total / net_per_unit_lift * 100.0) if net_per_unit_lift > 0 else 0.0

    # Sensitivity curve across probability thresholds
    sensitivity_curve = [_eval_cutoff(round(0.20 + 0.05 * i, 2)) for i in range(14)]
    best_point = max(sensitivity_curve, key=lambda x: x["net_savings_inr"])

    # Segment breakdown at chosen min_probability
    seg_buckets: Dict[str, List[Any]] = {}
    for r in targeted_rows:
        seg_buckets.setdefault(r[0].segment_name or "Core Subscribers", []).append(r)

    segment_breakdown = []
    for seg_k, grp in seg_buckets.items():
        g_exp_churn = sum(float(r[3].churn_probability) for r in grp)
        g_gross = sum(float(r[3].churn_probability) * float(r[1].monthly_charges) * horizon_months for r in grp) * lift
        g_cost = (len(grp) * outreach_cost_inr) + (g_gross * disc)
        g_net = g_gross - g_cost
        segment_breakdown.append(
            {
                "segment": seg_k,
                "targeted_customers": len(grp),
                "expected_retained": round(g_exp_churn * lift, 1),
                "gross_saved_inr": round(g_gross, 2),
                "total_cost_inr": round(g_cost, 2),
                "net_savings_inr": round(g_net, 2),
                "roi_pct": round((g_net / g_cost * 100.0) if g_cost > 0 else 0.0, 1),
            }
        )
    segment_breakdown.sort(key=lambda x: x["net_savings_inr"], reverse=True)

    return {
        "parameters": {
            "min_probability": min_probability,
            "discount_pct": discount_pct,
            "outreach_cost_inr": outreach_cost_inr,
            "retention_lift_pct": retention_lift_pct,
            "horizon_months": horizon_months,
            "contract_type": contract_type,
            "segment_name": segment_name,
            "total_eligible_portfolio": len(rows),
        },
        "summary": {
            **selected_summary,
            "breakeven_lift_pct": round(breakeven_lift_pct, 1),
            "optimal_threshold_by_net_savings": best_point["threshold"],
            "optimal_net_savings_inr": best_point["net_savings_inr"],
        },
        "sensitivity_curve": sensitivity_curve,
        "segment_breakdown": segment_breakdown,
    }


def _build_clv_tiers(df: pd.DataFrame) -> List[Dict[str, Any]]:
    tier_order = ["Platinum (Top 20%)", "Gold (50-80%)", "Silver (25-50%)", "Standard (<25%)"]
    clv_tiers = []
    for tier in tier_order:
        grp = df[df["clv_tier"] == tier]
        if grp.empty:
            continue
        clv_tiers.append(
            {
                "tier": tier,
                "customers": len(grp),
                "share_pct": round(float(len(grp) / len(df) * 100), 1),
                "avg_tenure": round(float(grp["tenure_months"].mean()), 1),
                "avg_monthly_charges": round(float(grp["monthly_charges"].mean()), 2),
                "avg_12m_clv": round(float(grp["clv_12m_total"].mean()), 2),
                "total_12m_clv": round(float(grp["clv_12m_total"].sum()), 2),
                "clv_at_risk_12m": round(float(grp["clv_at_risk_12m"].sum()), 2),
                "churn_rate": round(float(grp["actual_churn"].mean() * 100), 1),
            }
        )
    return clv_tiers


def _build_clv_risk_matrix(df: pd.DataFrame) -> List[Dict[str, Any]]:
    strategy_map = {
        ("High Value", "High"): "VIP Executive Call + Annual Lock-In",
        ("High Value", "Medium"): "Proactive Loyalty & Security Bundle",
        ("High Value", "Low"): "VIP Rewards & Multi-Service Upsell",
        ("Mid Value", "High"): "Contract Upgrade Discount (15%)",
        ("Mid Value", "Medium"): "Targeted Auto-Pay & Engagement Offer",
        ("Mid Value", "Low"): "Standard Loyalty Touchpoint",
        ("Standard Value", "High"): "Automated Digital Win-Back Offer",
        ("Standard Value", "Medium"): "Self-Serve Plan Optimization Email",
        ("Standard Value", "Low"): "Low-Touch Lifecycle Nurture",
    }
    matrix = []
    for vb in ["High Value", "Mid Value", "Standard Value"]:
        for rc in ["High", "Medium", "Low"]:
            grp = df[(df["value_bucket"] == vb) & (df["risk_category"] == rc)]
            matrix.append(
                {
                    "value_tier": vb,
                    "risk_category": rc,
                    "customers": len(grp),
                    "monthly_revenue_inr": round(float(grp["monthly_charges"].sum()), 2),
                    "clv_at_risk_12m_inr": round(float(grp["clv_at_risk_12m"].sum()), 2),
                    "strategy": strategy_map[(vb, rc)],
                }
            )
    return matrix


def _build_clv_dataframe(rows: List[Any]) -> pd.DataFrame:
    records = []
    for c, s, _cs, lp_r in rows:
        prob = float(lp_r.churn_probability) if lp_r else 0.25
        risk_cat = lp_r.risk_category if lp_r else "Low"
        monthly = float(s.monthly_charges)
        total_hist = float(s.total_charges)
        expected_12m = monthly * 12.0 * (1.0 - prob)
        expected_24m = monthly * 24.0 * ((1.0 - prob) ** 1.5)
        records.append(
            {
                "customer_id": c.customer_id,
                "tenure_months": c.tenure_months,
                "tenure_band": c.tenure_band,
                "contract_type": s.contract_type,
                "segment_name": c.segment_name or "Core Subscribers",
                "monthly_charges": monthly,
                "total_charges": total_hist,
                "actual_churn": bool(c.actual_churn),
                "churn_probability": prob,
                "risk_category": risk_cat,
                "expected_12m_clv": expected_12m,
                "expected_24m_clv": expected_24m,
                "clv_12m_total": total_hist + expected_12m,
                "clv_at_risk_12m": monthly * 12.0 * prob,
                "suggested_action": lp_r.suggested_action if lp_r else "Loyalty outreach",
            }
        )

    df = pd.DataFrame(records)
    q50 = float(df["clv_12m_total"].quantile(0.50))
    q80 = float(df["clv_12m_total"].quantile(0.80))
    q25 = float(df["clv_12m_total"].quantile(0.25))

    df["clv_tier"] = df["clv_12m_total"].apply(
        lambda val: (
            "Platinum (Top 20%)"
            if val >= q80
            else ("Gold (50-80%)" if val >= q50 else ("Silver (25-50%)" if val >= q25 else "Standard (<25%)"))
        )
    )
    df["value_bucket"] = df["clv_12m_total"].apply(
        lambda val: "High Value" if val >= q80 else ("Mid Value" if val >= q50 else "Standard Value")
    )
    return df


def get_clv_analysis(db: Session) -> Dict[str, Any]:
    """Deep Customer Lifetime Value analysis: realized, churn-adjusted 12M/24M CLV, tiers & risk matrix."""
    rows = _filtered_customer_rows(db)
    if not rows:
        return {}

    df = _build_clv_dataframe(rows)

    clv_tiers = _build_clv_tiers(df)
    matrix = _build_clv_risk_matrix(df)

    clv_by_contract = []
    for ct, grp in df.groupby("contract_type"):
        clv_by_contract.append(
            {
                "contract_type": ct,
                "customers": len(grp),
                "avg_historical_clv": round(float(grp["total_charges"].mean()), 2),
                "avg_expected_12m_clv": round(float(grp["expected_12m_clv"].mean()), 2),
                "avg_expected_24m_clv": round(float(grp["expected_24m_clv"].mean()), 2),
                "total_12m_clv_at_risk": round(float(grp["clv_at_risk_12m"].sum()), 2),
            }
        )

    vip_at_risk = (
        df[(df["value_bucket"].isin(["High Value", "Mid Value"])) & (df["risk_category"] == "High")]
        .sort_values("clv_at_risk_12m", ascending=False)
        .head(15)
        .to_dict(orient="records")
    )

    return {
        "kpis": {
            "total_historical_revenue_inr": round(float(df["total_charges"].sum()), 2),
            "total_expected_12m_forward_clv_inr": round(float(df["expected_12m_clv"].sum()), 2),
            "total_expected_24m_forward_clv_inr": round(float(df["expected_24m_clv"].sum()), 2),
            "total_12m_clv_at_risk_inr": round(float(df["clv_at_risk_12m"].sum()), 2),
            "avg_customer_12m_clv_inr": round(float(df["clv_12m_total"].mean()), 2),
            "high_value_high_risk_count": len(df[(df["value_bucket"] == "High Value") & (df["risk_category"] == "High")]),
        },
        "clv_tiers": clv_tiers,
        "clv_risk_matrix": matrix,
        "clv_by_contract": clv_by_contract,
        "top_high_value_at_risk": [
            {
                "customer_id": r["customer_id"],
                "segment_name": r["segment_name"],
                "contract_type": r["contract_type"],
                "tenure_months": int(r["tenure_months"]),
                "monthly_charges": round(float(r["monthly_charges"]), 2),
                "clv_12m_total": round(float(r["clv_12m_total"]), 2),
                "clv_at_risk_12m": round(float(r["clv_at_risk_12m"]), 2),
                "churn_probability": round(float(r["churn_probability"]), 4),
                "suggested_action": r["suggested_action"],
            }
            for r in vip_at_risk
        ],
    }


def analyze_threshold_and_calibration(
    fn_cost_inr: float = 2000.0,
    fp_cost_inr: float = 250.0,
    retention_lift: float = 0.35,
    selected_threshold: float = 0.50,
) -> Dict[str, Any]:
    """Compute live threshold trade-off sweep and calibration analysis on held-out test scores."""
    report = _load_model_report()
    eval_path = Path(settings.ARTIFACTS_DIR) / "test_eval_predictions.parquet"
    if not eval_path.exists():
        return {
            "calibration_comparison": report.get("calibration_comparison", {}),
            "threshold_sweep": report.get("threshold_sweep", {}),
            "selected_metrics": {},
        }

    df_eval = pd.read_parquet(eval_path)
    y_true = df_eval["y_true"].values
    y_prob = df_eval["y_prob"].values

    sweep = compute_threshold_sweep(
        y_true=y_true,
        y_prob=y_prob,
        fn_cost=fn_cost_inr,
        fp_cost=fp_cost_inr,
        retention_lift=retention_lift,
    )
    selected_metrics = compute_classification_metrics(y_true, y_prob, threshold=selected_threshold)

    return {
        "champion_model": report.get("champion_model", "Champion Model"),
        "model_version": report.get("model_version", "v1.0.0"),
        "calibration_comparison": report.get("calibration_comparison", {}),
        "threshold_sweep": sweep,
        "selected_metrics": selected_metrics,
    }


def _build_slice_health(report: Dict[str, Any]) -> List[Dict[str, Any]]:
    slice_health = []
    for group_name, entries in (report.get("slice_analysis") or {}).items():
        for e in entries:
            roc = e.get("roc_auc")
            gap = abs(e["predicted_avg_prob"] - e["actual_churn_rate"])
            health = "Watch" if (roc is not None and roc < 0.72) or gap > 0.12 else "Healthy"
            slice_health.append(
                {
                    "dimension": group_name,
                    "slice": e["slice_value"],
                    "samples": e["sample_count"],
                    "actual_churn_pct": round(e["actual_churn_rate"] * 100, 1),
                    "predicted_prob_pct": round(e["predicted_avg_prob"] * 100, 1),
                    "calibration_gap_pct": round((e["predicted_avg_prob"] - e["actual_churn_rate"]) * 100, 1),
                    "f1_score": e["f1_score"],
                    "roc_auc": roc,
                    "health": health,
                }
            )
    return slice_health


def _collect_drift_alerts(
    num_drift: Dict[str, Any],
    cat_drift: List[Dict[str, Any]],
    pred_drift: Dict[str, Any],
) -> List[Dict[str, Any]]:
    alerts = [
        {"type": "Numerical Feature", "target": fd["feature"], "psi": fd["psi"], "severity": fd["severity"]}
        for fd in num_drift.get("feature_details", [])
        if fd["drift_detected"]
    ]
    alerts.extend(
        {"type": "Categorical Feature", "target": cd["feature"], "psi": cd["psi"], "severity": cd["severity"]}
        for cd in cat_drift
        if cd["drift_detected"]
    )
    if pred_drift.get("drift_detected"):
        alerts.append(
            {
                "type": "Prediction Score",
                "target": "churn_probability",
                "psi": pred_drift["psi"],
                "severity": pred_drift["status"],
            }
        )
    return alerts


def get_advanced_model_monitoring(db: Session, scenario: str = "current_db") -> Dict[str, Any]:
    """Run numerical, categorical, prediction-score drift, and slice health monitoring."""
    report = _load_model_report()
    baseline_path = Path(settings.ARTIFACTS_DIR) / "drift_baseline.parquet"
    if not baseline_path.exists():
        return {"status": "Artifacts Missing"}

    ref_df = pd.read_parquet(baseline_path)
    lp = _latest_predictions_subquery(db)
    lp_alias = aliased(ChurnPrediction, lp)
    query = (
        db.query(Customer, Subscription, CustomerService, lp_alias)
        .join(Subscription, Customer.customer_id == Subscription.customer_id)
        .join(CustomerService, Customer.customer_id == CustomerService.customer_id)
        .outerjoin(lp_alias, Customer.customer_id == lp_alias.customer_id)
    )

    if scenario == "recent_0_6m":
        query = query.filter(Customer.tenure_months <= 6)
    elif scenario == "fiber_optic":
        query = query.filter(CustomerService.internet_service == "Fiber optic")

    rows = query.limit(2000).all()
    if not rows:
        return {"status": "No Current Data"}

    curr_df = pd.DataFrame(
        [
            {
                "tenure": float(c.tenure_months),
                "MonthlyCharges": float(s.monthly_charges),
                "TotalCharges": float(s.total_charges),
                "service_count": float(cs.service_count),
                "avg_monthly_spend": float(
                    (s.total_charges / c.tenure_months) if c.tenure_months > 0 else s.monthly_charges
                ),
                "Contract": s.contract_type,
                "InternetService": cs.internet_service,
                "PaymentMethod": s.payment_method,
                "TechSupport": cs.tech_support,
                "predicted_prob": float(lp_r.churn_probability) if lp_r else 0.25,
            }
            for c, s, cs, lp_r in rows
        ]
    )

    if scenario == "simulated_price_shift":
        curr_df["MonthlyCharges"] = (curr_df["MonthlyCharges"] * 1.28).round(2)
        curr_df["tenure"] = (curr_df["tenure"] * 0.55).round(0)
        curr_df["avg_monthly_spend"] = (curr_df["avg_monthly_spend"] * 1.25).round(2)
        curr_df["predicted_prob"] = (curr_df["predicted_prob"] * 1.25).clip(0.01, 0.99)

    detector = DataDriftDetector()
    num_drift = detector.detect_feature_drift(ref_df, curr_df, MONITORED_TELCO_NUMERIC_FEATURES)
    cat_drift = detector.detect_categorical_drift(ref_df, curr_df, MONITORED_TELCO_CATEGORICAL_FEATURES)
    pred_drift = detector.detect_prediction_drift(
        ref_df["predicted_prob"].values if "predicted_prob" in ref_df.columns else curr_df["predicted_prob"].values,
        curr_df["predicted_prob"].values,
    )

    slice_health = _build_slice_health(report)
    alerts = _collect_drift_alerts(num_drift, cat_drift, pred_drift)

    return {
        "scenario": scenario,
        "sample_size": len(curr_df),
        "baseline_size": len(ref_df),
        "overall_status": "Drift Alert" if len(alerts) >= 2 else ("Watch" if len(alerts) == 1 else "Healthy"),
        "active_alerts": alerts,
        "numerical_drift": num_drift,
        "categorical_drift": cat_drift,
        "prediction_drift": pred_drift,
        "slice_health": slice_health,
    }


def get_campaign_effectiveness_analytics(db: Session) -> Dict[str, Any]:
    """Compute portfolio retention funnel, offer-type comparison, and campaign ROI metrics."""
    campaigns = list_campaigns(db)
    all_assignments = db.query(CampaignCustomer).all()
    all_outcomes = db.query(CampaignOutcome).all()

    total_assigned = len(all_assignments)
    status_counts: Dict[str, int] = {}
    for a in all_assignments:
        status_counts[a.response_status] = status_counts.get(a.response_status, 0) + 1

    contacted_or_progressed = sum(
        cnt for st, cnt in status_counts.items() if st in ("Contacted", "Accepted Offer", "Retained", "Churned", "Declined")
    )
    accepted_or_retained = sum(cnt for st, cnt in status_counts.items() if st in ("Accepted Offer", "Retained"))
    retained_outcomes = sum(1 for o in all_outcomes if o.retained)
    total_outcomes = len(all_outcomes)
    total_cost = sum(float(o.intervention_cost_inr) for o in all_outcomes)
    total_saved = sum(float(o.estimated_revenue_saved_inr) for o in all_outcomes)
    net_gain = total_saved - total_cost
    overall_roi_pct = (net_gain / total_cost * 100.0) if total_cost > 0 else 0.0
    cost_per_save = (total_cost / retained_outcomes) if retained_outcomes > 0 else 0.0

    by_campaign = []
    tier_map: Dict[str, Dict[str, float]] = {}
    for c in campaigns:
        cost = float(c["intervention_cost_inr"])
        saved = float(c["estimated_revenue_saved_inr"])
        net = saved - cost
        roi = (net / cost * 100.0) if cost > 0 else 0.0
        by_campaign.append(
            {
                "campaign_id": c["campaign_id"],
                "name": c["name"],
                "offer_type": c["offer_type"],
                "target_risk_tier": c["target_risk_tier"],
                "status": c["status"],
                "assigned_count": c["assigned_count"],
                "outcomes_recorded": c["outcomes_recorded"],
                "retained_count": c["retained_count"],
                "retention_rate_pct": c["retention_rate_pct"],
                "intervention_cost_inr": round(cost, 2),
                "estimated_revenue_saved_inr": round(saved, 2),
                "net_gain_inr": round(net, 2),
                "roi_pct": round(roi, 1),
            }
        )
        t_bucket = tier_map.setdefault(
            c["target_risk_tier"],
            {"assigned": 0, "outcomes": 0, "retained": 0, "cost_inr": 0.0, "saved_inr": 0.0},
        )
        t_bucket["assigned"] += c["assigned_count"]
        t_bucket["outcomes"] += c["outcomes_recorded"]
        t_bucket["retained"] += c["retained_count"]
        t_bucket["cost_inr"] += cost
        t_bucket["saved_inr"] += saved

    by_risk_tier = [
        {
            "risk_tier": tier,
            "assigned": int(vals["assigned"]),
            "outcomes": int(vals["outcomes"]),
            "retained": int(vals["retained"]),
            "win_rate_pct": round(vals["retained"] / vals["outcomes"] * 100.0, 1) if vals["outcomes"] > 0 else 0.0,
            "cost_inr": round(vals["cost_inr"], 2),
            "revenue_saved_inr": round(vals["saved_inr"], 2),
            "net_gain_inr": round(vals["saved_inr"] - vals["cost_inr"], 2),
        }
        for tier, vals in tier_map.items()
    ]

    funnel = [
        {"stage": "Assigned to Campaign", "count": total_assigned},
        {"stage": "Contacted / Reached", "count": contacted_or_progressed},
        {"stage": "Accepted / Retained", "count": accepted_or_retained},
        {"stage": "Verified Retained Outcome", "count": retained_outcomes},
    ]

    by_response_status = [
        {
            "status": k,
            "count": v,
            "share_pct": round(v / max(1, total_assigned) * 100.0, 1),
        }
        for k, v in sorted(status_counts.items(), key=lambda kv: kv[1], reverse=True)
    ]

    return {
        "kpis": {
            "total_assigned": total_assigned,
            "total_outcomes": total_outcomes,
            "retained_customers": retained_outcomes,
            "win_rate_pct": round(retained_outcomes / max(1, total_outcomes) * 100.0, 1) if total_outcomes > 0 else 0.0,
            "total_cost_inr": round(total_cost, 2),
            "total_revenue_saved_inr": round(total_saved, 2),
            "net_gain_inr": round(net_gain, 2),
            "overall_roi_pct": round(overall_roi_pct, 1),
            "cost_per_retained_inr": round(cost_per_save, 2),
        },
        "funnel": funnel,
        "by_response_status": by_response_status,
        "by_campaign": by_campaign,
        "by_risk_tier": by_risk_tier,
    }


def get_nba_portfolio(
    db: Session,
    action_code: Optional[str] = None,
    risk_category: Optional[str] = None,
    clv_tier: Optional[str] = None,
    contract_type: Optional[str] = None,
    segment_name: Optional[str] = None,
    max_campaign_cost_inr: Optional[float] = None,
    cost_multiplier: float = 1.0,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    """Run the Next Best Action Engine across the customer portfolio and aggregate playbook ROI."""
    rows = _filtered_customer_rows(
        db,
        contract_type=contract_type if contract_type and contract_type != "All" else None,
    )
    engine = NextBestActionEngine()

    all_recs: List[Dict[str, Any]] = []
    playbook_stats: Dict[str, Dict[str, Any]] = {}

    for c, s, cs, lp_r in rows:
        prob = float(lp_r.churn_probability) if lp_r else 0.25
        seg = c.segment_name or "Core Subscribers"
        rec = engine.recommend(
            customer_id=c.customer_id,
            churn_probability=prob,
            monthly_charges=float(s.monthly_charges),
            total_charges=float(s.total_charges),
            contract_type=s.contract_type,
            segment_name=seg,
            shap_drivers=(lp_r.shap_drivers if lp_r else []) or [],
            internet_service=cs.internet_service,
            tech_support=cs.tech_support,
            online_security=cs.online_security,
            max_campaign_cost_inr=max_campaign_cost_inr,
            cost_multiplier=cost_multiplier,
        )

        # Aggregate portfolio playbook counts before UI filtering
        pb_key = rec["action_code"]
        bucket = playbook_stats.setdefault(
            pb_key,
            {
                "action_code": pb_key,
                "action_title": rec["action_title"],
                "channel": rec["channel"],
                "customers": 0,
                "total_cost_inr": 0.0,
                "total_gross_saved_inr": 0.0,
                "total_net_value_inr": 0.0,
            },
        )
        bucket["customers"] += 1
        bucket["total_cost_inr"] += rec["estimated_cost_inr"]
        bucket["total_gross_saved_inr"] += rec["expected_gross_saved_inr"]
        bucket["total_net_value_inr"] += rec["expected_net_value_inr"]

        # Apply filters
        if action_code and action_code != "All" and rec["action_code"] != action_code:
            continue
        if risk_category and risk_category != "All" and rec["risk_category"] != risk_category:
            continue
        if clv_tier and clv_tier != "All" and rec["clv_tier"] != clv_tier:
            continue
        if segment_name and segment_name != "All" and rec["segment_name"] != segment_name:
            continue
        if search:
            q = search.strip().lower()
            if (
                q not in rec["customer_id"].lower()
                and q not in rec["action_title"].lower()
                and q not in rec["situation_label"].lower()
                and q not in rec["top_shap_driver"].lower()
            ):
                continue

        all_recs.append(rec)

    all_recs.sort(key=lambda x: (x["expected_net_value_inr"], x["churn_probability"]), reverse=True)
    total_filtered = len(all_recs)
    offset = max(0, (page - 1) * page_size)
    page_items = all_recs[offset : offset + page_size]

    playbook_summary = []
    for pb in playbook_stats.values():
        c_sum = pb["total_cost_inr"]
        net_sum = pb["total_net_value_inr"]
        playbook_summary.append(
            {
                **pb,
                "total_cost_inr": round(c_sum, 2),
                "total_gross_saved_inr": round(pb["total_gross_saved_inr"], 2),
                "total_net_value_inr": round(net_sum, 2),
                "avg_roi_pct": round((net_sum / c_sum * 100.0) if c_sum > 0 else 0.0, 1),
            }
        )
    playbook_summary.sort(key=lambda x: x["total_net_value_inr"], reverse=True)

    total_cost = sum(p["total_cost_inr"] for p in playbook_summary)
    total_net = sum(p["total_net_value_inr"] for p in playbook_summary)
    total_gross = sum(p["total_gross_saved_inr"] for p in playbook_summary)

    return {
        "kpis": {
            "total_evaluated": len(rows),
            "matching_customers": total_filtered,
            "total_campaign_cost_inr": round(total_cost, 2),
            "total_expected_gross_saved_inr": round(total_gross, 2),
            "total_expected_net_value_inr": round(total_net, 2),
            "portfolio_roi_pct": round((total_net / total_cost * 100.0) if total_cost > 0 else 0.0, 1),
            "p1_critical_count": sum(1 for r in all_recs if r["priority"].startswith("P1")),
        },
        "playbook_summary": playbook_summary,
        "page": page,
        "page_size": page_size,
        "total": total_filtered,
        "items": page_items,
    }


def evaluate_nba_what_if(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate the Next Best Action Engine for a custom what-if customer scenario."""
    engine = NextBestActionEngine()
    feat = str(payload.get("top_driver_feature", "Contract"))
    shap_drivers = [
        {
            "feature": feat,
            "label": FEATURE_LABELS.get(feat, feat),
            "value": payload.get("contract_type") if feat == "Contract" else payload.get("monthly_charges"),
            "shap_value": 0.42 if float(payload.get("churn_probability", 0.5)) >= 0.30 else -0.25,
            "direction": "increases_risk" if float(payload.get("churn_probability", 0.5)) >= 0.30 else "decreases_risk",
        }
    ]
    return engine.recommend(
        customer_id=str(payload.get("customer_id", "SIM-NBA-001")),
        churn_probability=float(payload.get("churn_probability", 0.78)),
        monthly_charges=float(payload.get("monthly_charges", 95.0)),
        total_charges=float(payload.get("total_charges", 2400.0)),
        contract_type=str(payload.get("contract_type", "Month-to-month")),
        segment_name=str(payload.get("segment_name", "High-Value At-Risk")),
        shap_drivers=shap_drivers,
        internet_service=str(payload.get("internet_service", "Fiber optic")),
        tech_support=str(payload.get("tech_support", "No")),
        online_security=str(payload.get("online_security", "No")),
        max_campaign_cost_inr=payload.get("max_campaign_cost_inr"),
        cost_multiplier=float(payload.get("cost_multiplier", 1.0)),
    )


