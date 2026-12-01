"""Real-time and batch churn inference service using persisted champion pipeline & SHAP."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import joblib
import pandas as pd

from ml.evaluation.metrics import classify_risk_band
from ml.explainability.shap_explainer import TelcoShapExplainer, recommend_retention_focus
from ml.features.telco_features import ALL_MODEL_FEATURES, engineer_telco_features

ARTIFACTS_DIR = Path("ml/models/artifacts")


class ChurnPredictorService:
    """Loads persisted ML pipeline, segmentation model, and SHAP explainer for scoring."""

    def __init__(self, artifacts_dir: Path | str = ARTIFACTS_DIR) -> None:
        self.artifacts_dir = Path(artifacts_dir)
        self.pipeline = None
        self.explainer: TelcoShapExplainer | None = None
        self.segmentation = None
        self.report: Dict[str, Any] = {}
        self.model_version = "v1.0.0"
        self.loaded = False
        self._load_artifacts()

    def _load_artifacts(self) -> None:
        pipe_path = self.artifacts_dir / "champion_pipeline.joblib"
        bg_path = self.artifacts_dir / "shap_background.joblib"
        seg_path = self.artifacts_dir / "segmentation.joblib"
        report_path = self.artifacts_dir / "model_report.json"

        if not pipe_path.exists():
            return

        self.pipeline = joblib.load(pipe_path)
        bg_df = joblib.load(bg_path) if bg_path.exists() else None
        self.explainer = TelcoShapExplainer(self.pipeline, background_df=bg_df)
        if seg_path.exists():
            self.segmentation = joblib.load(seg_path)
        if report_path.exists():
            with open(report_path, "r", encoding="utf-8") as f:
                self.report = json.load(f)
            self.model_version = self.report.get("model_version", "v1.0.0")
        self.loaded = True

    def ensure_loaded(self) -> None:
        if not self.loaded:
            self._load_artifacts()
        if not self.loaded or self.pipeline is None:
            raise RuntimeError(
                "Trained model artifacts not found. Run `python -m ml.training.train_pipeline` first."
            )

    def predict_batch(self, records: List[Dict[str, Any]], top_k_shap: int = 5) -> List[Dict[str, Any]]:
        self.ensure_loaded()
        df_raw = pd.DataFrame(records)
        df_feat = engineer_telco_features(df_raw)
        X = df_feat[ALL_MODEL_FEATURES]

        probs = self.pipeline.predict_proba(X)[:, 1]
        explanations = (
            self.explainer.explain_customers(df_feat, top_k=top_k_shap)
            if self.explainer is not None
            else [[] for _ in range(len(df_feat))]
        )

        segments = (
            self.segmentation.predict(df_feat)["segment_name"].tolist()
            if self.segmentation is not None
            else ["Core Subscribers"] * len(df_feat)
        )

        now_iso = datetime.now(timezone.utc).isoformat()
        champ_metrics = next(
            (m["test"] for m in self.report.get("model_comparisons", []) if m.get("is_champion")),
            {},
        )

        results: List[Dict[str, Any]] = []
        for idx in range(len(df_feat)):
            prob = float(probs[idx])
            risk = classify_risk_band(prob)
            row_dict = df_feat.iloc[idx].to_dict()
            drivers = explanations[idx]
            rec = recommend_retention_focus(row_dict, prob, drivers)
            monthly = float(row_dict.get("MonthlyCharges", 0.0))
            confidence = round(float(abs(prob - 0.5) * 2.0), 4)

            results.append(
                {
                    "customer_id": str(records[idx].get("customerID") or records[idx].get("customer_id") or f"CUST-{idx+1}"),
                    "churn_probability": round(prob, 4),
                    "risk_category": risk,
                    "confidence_score": confidence,
                    "monthly_revenue_at_risk": round(monthly * prob, 2),
                    "monthly_charges": round(monthly, 2),
                    "segment_name": segments[idx],
                    "suggested_retention_focus": rec["suggested_focus"],
                    "suggested_action": rec["suggested_action"],
                    "shap_drivers": drivers,
                    "model_name": self.report.get("champion_model", "Champion Classifier"),
                    "model_version": self.model_version,
                    "calibration_brier_score": champ_metrics.get("brier_score"),
                    "predicted_at": now_iso,
                }
            )
        return results

    def predict_one(self, record: Dict[str, Any], top_k_shap: int = 5) -> Dict[str, Any]:
        return self.predict_batch([record], top_k_shap=top_k_shap)[0]
