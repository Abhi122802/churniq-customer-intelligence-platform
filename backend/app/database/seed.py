"""Database seeder populating IBM Telco customers, ML predictions, campaigns, and users."""
from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

import joblib
import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.core.logging import logger
from app.core.security import hash_password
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
    User,
)
from ml.data.telco_loader import DEFAULT_RAW_PATH, load_and_clean_telco_data
from ml.evaluation.metrics import classify_risk_band
from ml.explainability.shap_explainer import TelcoShapExplainer, recommend_retention_focus
from ml.features.telco_features import ALL_MODEL_FEATURES, engineer_telco_features
from ml.training.train_pipeline import run_training_pipeline


def _seed_default_users(db: Session) -> None:
    defaults = [
        ("admin@churniq.ai", "Aarav Sharma (Retention Admin)", "Admin@123", "admin"),
        ("analyst@churniq.ai", "Priya Nair (Customer Success Analyst)", "Analyst@123", "analyst"),
        ("viewer@churniq.ai", "Vikram Rao (Executive Viewer)", "Viewer@123", "viewer"),
    ]
    added = False
    for email, full_name, pwd, role in defaults:
        if db.query(User).filter(User.email == email).first() is None:
            db.add(
                User(
                    user_id=str(uuid.uuid4()),
                    email=email,
                    full_name=full_name,
                    password_hash=hash_password(pwd),
                    role=role,
                    is_active=True,
                )
            )
            added = True
    if added:
        db.commit()


def seed_database_if_empty(force: bool = False) -> Dict[str, Any]:
    """Ensure DB schema exists and populate with cleaned IBM Telco records + ML predictions."""
    init_db()
    db = SessionLocal()
    try:
        _seed_default_users(db)

        if not force and db.query(Customer).count() > 0:
            return {"status": "already_seeded", "customers": db.query(Customer).count()}

        # Clear existing data if force=True
        if force:
            db.query(CampaignOutcome).delete()
            db.query(CampaignCustomer).delete()
            db.query(RetentionCampaign).delete()
            db.query(ChurnPrediction).delete()
            db.query(BillingRecord).delete()
            db.query(CustomerService).delete()
            db.query(Subscription).delete()
            db.query(Customer).delete()
            db.query(ModelVersion).delete()
            db.commit()

        clean_path = Path(settings.CLEAN_DATA_PATH)
        if not clean_path.exists():
            df_clean, _ = load_and_clean_telco_data(raw_path=DEFAULT_RAW_PATH, processed_path=clean_path)
        else:
            df_clean = pd.read_csv(clean_path)

        artifacts_dir = Path(settings.ARTIFACTS_DIR)
        pipe_path = artifacts_dir / "champion_pipeline.joblib"
        report_path = artifacts_dir / "model_report.json"

        if not pipe_path.exists() or not report_path.exists():
            logger.info("ML artifacts not found during seeding; running training pipeline...")
            run_training_pipeline(
                raw_path=DEFAULT_RAW_PATH,
                processed_path=clean_path,
                artifacts_dir=artifacts_dir,
            )

        pipeline = joblib.load(pipe_path)
        bg_df = joblib.load(artifacts_dir / "shap_background.joblib")
        seg_model = joblib.load(artifacts_dir / "segmentation.joblib")
        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        df_feat = engineer_telco_features(df_clean)
        df_seg = seg_model.predict(df_feat)
        probs = pipeline.predict_proba(df_feat[ALL_MODEL_FEATURES])[:, 1]

        explainer = TelcoShapExplainer(pipeline, background_df=bg_df)
        shap_all = explainer.explain_customers(df_feat, top_k=5)

        model_version = report.get("model_version", "v1.0.0")
        champ_name = report.get("champion_model", "XGBoost")
        champ_test = next(
            (m["test"] for m in report.get("model_comparisons", []) if m.get("is_champion")),
            {},
        )

        db.add(
            ModelVersion(
                model_version_id=str(uuid.uuid4()),
                version_tag=model_version,
                algorithm=champ_name,
                accuracy=champ_test.get("accuracy"),
                precision_score=champ_test.get("precision"),
                recall_score=champ_test.get("recall"),
                f1_score=champ_test.get("f1_score"),
                roc_auc=champ_test.get("roc_auc"),
                pr_auc=champ_test.get("pr_auc"),
                brier_score=champ_test.get("brier_score"),
                is_active=True,
                metrics_payload=report,
            )
        )

        ref_today = date(2026, 11, 1)
        now_dt = datetime.now(timezone.utc).replace(tzinfo=None)

        customers_objs: List[Customer] = []
        subs_objs: List[Subscription] = []
        services_objs: List[CustomerService] = []
        billing_objs: List[BillingRecord] = []
        pred_objs: List[ChurnPrediction] = []
        high_risk_ids: List[str] = []
        medium_risk_ids: List[str] = []
        low_risk_ids: List[str] = []
        monthly_map: Dict[str, float] = {}

        for idx, row in df_feat.iterrows():
            cid = str(row["customerID"])
            tenure = int(row["tenure"])
            monthly = float(row["MonthlyCharges"])
            total = float(row["TotalCharges"])
            actual_churn = int(row["churn"]) == 1
            seg_name = str(df_seg.loc[idx, "segment_name"])
            signup = ref_today - timedelta(days=max(1, tenure) * 30)

            customers_objs.append(
                Customer(
                    customer_id=cid,
                    gender=str(row["gender"]),
                    senior_citizen=int(row["SeniorCitizen"]) == 1,
                    partner=str(row["Partner"]) == "Yes",
                    dependents=str(row["Dependents"]) == "Yes",
                    tenure_months=tenure,
                    tenure_band=str(row["tenure_band"]),
                    segment_name=seg_name,
                    actual_churn=actual_churn,
                    signup_date=signup,
                )
            )
            subs_objs.append(
                Subscription(
                    subscription_id=str(uuid.uuid4()),
                    customer_id=cid,
                    contract_type=str(row["Contract"]),
                    paperless_billing=str(row["PaperlessBilling"]) == "Yes",
                    payment_method=str(row["PaymentMethod"]),
                    monthly_charges=monthly,
                    total_charges=total,
                    monthly_charge_band=str(row["monthly_charge_band"]),
                    status="Churned" if actual_churn else "Active",
                )
            )
            services_objs.append(
                CustomerService(
                    service_record_id=str(uuid.uuid4()),
                    customer_id=cid,
                    phone_service=str(row["PhoneService"]),
                    multiple_lines=str(row["MultipleLines"]),
                    internet_service=str(row["InternetService"]),
                    online_security=str(row["OnlineSecurity"]),
                    online_backup=str(row["OnlineBackup"]),
                    device_protection=str(row["DeviceProtection"]),
                    tech_support=str(row["TechSupport"]),
                    streaming_tv=str(row["StreamingTV"]),
                    streaming_movies=str(row["StreamingMovies"]),
                    service_count=int(row["service_count"]),
                )
            )
            # Store recent monthly billing record per customer
            billing_objs.append(
                BillingRecord(
                    billing_id=str(uuid.uuid4()),
                    customer_id=cid,
                    billing_period=ref_today.replace(day=1),
                    amount_inr=monthly,
                    payment_method=str(row["PaymentMethod"]),
                    payment_status="Paid" if not actual_churn else "Pending",
                )
            )

            prob = float(probs[idx])
            risk = classify_risk_band(prob)
            drivers = shap_all[idx]
            rec = recommend_retention_focus(row, prob, drivers)
            monthly_map[cid] = monthly

            if risk == "High":
                high_risk_ids.append(cid)
            elif risk == "Medium":
                medium_risk_ids.append(cid)
            else:
                low_risk_ids.append(cid)

            pred_objs.append(
                ChurnPrediction(
                    prediction_id=str(uuid.uuid4()),
                    customer_id=cid,
                    model_version=model_version,
                    churn_probability=round(prob, 4),
                    risk_category=risk,
                    confidence_score=round(abs(prob - 0.5) * 2.0, 4),
                    monthly_revenue_at_risk=round(monthly * prob, 2),
                    suggested_focus=rec["suggested_focus"],
                    suggested_action=rec["suggested_action"],
                    shap_drivers=drivers,
                    predicted_at=now_dt,
                )
            )

        db.bulk_save_objects(customers_objs)
        db.bulk_save_objects(subs_objs)
        db.bulk_save_objects(services_objs)
        db.bulk_save_objects(billing_objs)
        db.bulk_save_objects(pred_objs)

        # Seed 3 starter retention campaigns with tracked assignments & outcomes
        camp1_id = str(uuid.uuid4())
        camp2_id = str(uuid.uuid4())
        camp3_id = str(uuid.uuid4())

        db.add_all(
            [
                RetentionCampaign(
                    campaign_id=camp1_id,
                    name="Annual Contract Upgrade Shield",
                    description="Targets Month-to-month High-Risk Fiber Optic subscribers with 15% 1-year contract lock-in discount.",
                    target_risk_tier="High",
                    offer_type="Contract Renewal Offer (15% Annual Discount)",
                    status="Active",
                    budget_inr=75000.0,
                    created_by="Aarav Sharma",
                ),
                RetentionCampaign(
                    campaign_id=camp2_id,
                    name="Tech Support & Security Care Bundle",
                    description="Complimentary 90-day Tech Support + Online Security bundle for unprotected medium/high-risk customers.",
                    target_risk_tier="Medium",
                    offer_type="Free Tech Support & Security Trial (90 Days)",
                    status="Active",
                    budget_inr=45000.0,
                    created_by="Priya Nair",
                ),
                RetentionCampaign(
                    campaign_id=camp3_id,
                    name="Auto-Pay Convenience Cashback",
                    description="Incentivizes Electronic Check users to switch to Bank Transfer or Credit Card Auto-Pay.",
                    target_risk_tier="Medium",
                    offer_type="₹10/mo Auto-Pay Billing Credit",
                    status="Active",
                    budget_inr=30000.0,
                    created_by="Priya Nair",
                ),
            ]
        )

        # Assign top sample customers from each tier
        for i, cid in enumerate(high_risk_ids[:15]):
            status_val = ["Retained", "Retained", "Contacted", "Churned", "Accepted Offer"][i % 5]
            db.add(
                CampaignCustomer(
                    assignment_id=str(uuid.uuid4()),
                    campaign_id=camp1_id,
                    customer_id=cid,
                    assigned_action="Contract renewal offer (15% 1-year discount)",
                    response_status=status_val,
                )
            )
            if status_val in ("Retained", "Churned"):
                retained = status_val == "Retained"
                m_val = monthly_map.get(cid, 80.0)
                db.add(
                    CampaignOutcome(
                        outcome_id=str(uuid.uuid4()),
                        campaign_id=camp1_id,
                        customer_id=cid,
                        retained=retained,
                        intervention_cost_inr=round(m_val * 0.15 * 6, 2),
                        estimated_revenue_saved_inr=round(m_val * 12, 2) if retained else 0.0,
                        notes="Tracked retention call & contract conversion" if retained else "Customer declined renewal",
                    )
                )

        for i, cid in enumerate(medium_risk_ids[:12]):
            status_val = ["Retained", "Accepted Offer", "Contacted", "Pending"][i % 4]
            db.add(
                CampaignCustomer(
                    assignment_id=str(uuid.uuid4()),
                    campaign_id=camp2_id,
                    customer_id=cid,
                    assigned_action="90-day complimentary Tech Support & Online Security",
                    response_status=status_val,
                )
            )
            if status_val == "Retained":
                m_val = monthly_map.get(cid, 65.0)
                db.add(
                    CampaignOutcome(
                        outcome_id=str(uuid.uuid4()),
                        campaign_id=camp2_id,
                        customer_id=cid,
                        retained=True,
                        intervention_cost_inr=25.0,
                        estimated_revenue_saved_inr=round(m_val * 12, 2),
                        notes="Enrolled in security trial and renewed monthly plan",
                    )
                )

        for i, cid in enumerate(medium_risk_ids[12:20]):
            status_val = ["Retained", "Contacted", "Pending", "Retained"][i % 4]
            db.add(
                CampaignCustomer(
                    assignment_id=str(uuid.uuid4()),
                    campaign_id=camp3_id,
                    customer_id=cid,
                    assigned_action="Auto-pay enrollment incentive",
                    response_status=status_val,
                )
            )
            if status_val == "Retained":
                m_val = monthly_map.get(cid, 55.0)
                db.add(
                    CampaignOutcome(
                        outcome_id=str(uuid.uuid4()),
                        campaign_id=camp3_id,
                        customer_id=cid,
                        retained=True,
                        intervention_cost_inr=15.0,
                        estimated_revenue_saved_inr=round(m_val * 12, 2),
                        notes="Switched from Electronic check to Credit card automatic",
                    )
                )

        db.commit()
        return {
            "status": "seeded",
            "customers": len(customers_objs),
            "high_risk": len(high_risk_ids),
            "medium_risk": len(medium_risk_ids),
            "low_risk": len(low_risk_ids),
        }
    finally:
        db.close()


if __name__ == "__main__":
    res = seed_database_if_empty(force=True)
    print("Database seeding result:", res)
