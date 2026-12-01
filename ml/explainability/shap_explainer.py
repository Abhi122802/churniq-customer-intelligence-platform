"""SHAP explainability wrapper for Telco churn pipelines."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import shap
from sklearn.pipeline import Pipeline

from ml.features.telco_features import (
    ALL_MODEL_FEATURES,
    engineer_telco_features,
    map_transformed_feature_to_original,
)

FEATURE_LABELS: Dict[str, str] = {
    "Contract": "Contract Type",
    "tenure": "Customer Tenure (Months)",
    "tenure_band": "Tenure Band",
    "MonthlyCharges": "Monthly Charges",
    "TotalCharges": "Total Charges",
    "InternetService": "Internet Service",
    "OnlineSecurity": "Online Security",
    "TechSupport": "Tech Support",
    "PaymentMethod": "Payment Method",
    "PaperlessBilling": "Paperless Billing",
    "service_count": "Subscribed Services Count",
    "has_security_support": "Security / Tech Support Coverage",
    "is_month_to_month": "Month-to-Month Commitment",
    "contract_months": "Contract Commitment Length",
    "is_auto_pay": "Automatic Payment Enrolled",
    "avg_monthly_spend": "Average Monthly Spend",
    "charge_delta": "Charge Change vs Historical Avg",
    "monthly_charge_band": "Monthly Charge Band",
    "SeniorCitizen": "Senior Citizen Status",
    "Partner": "Partner Status",
    "Dependents": "Dependents",
    "MultipleLines": "Multiple Lines",
    "OnlineBackup": "Online Backup",
    "DeviceProtection": "Device Protection",
    "StreamingTV": "Streaming TV",
    "StreamingMovies": "Streaming Movies",
    "PhoneService": "Phone Service",
    "has_internet": "Has Internet Service",
    "has_streaming": "Has Streaming Services",
    "gender": "Gender",
    "total_charges_was_missing": "New Zero-Tenure Billing Flag",
}


class TelcoShapExplainer:
    """Computes global and local SHAP explanations mapped back to business features."""

    def __init__(self, pipeline: Pipeline, background_df: Optional[pd.DataFrame] = None) -> None:
        self.pipeline = pipeline
        self.preprocessor = pipeline.named_steps["preprocessor"]
        self.estimator = pipeline.named_steps["classifier"]
        self.transformed_feature_names = list(self.preprocessor.get_feature_names_out())
        self.original_feature_map = [
            map_transformed_feature_to_original(name) for name in self.transformed_feature_names
        ]
        self._explainer = self._build_explainer(background_df)

    def _build_explainer(self, background_df: Optional[pd.DataFrame]) -> Any:
        estimator_name = type(self.estimator).__name__.lower()
        if any(k in estimator_name for k in ("xgb", "lgbm", "randomforest", "decisiontree")):
            return shap.TreeExplainer(self.estimator)

        if background_df is None:
            raise ValueError("Linear models require background_df to initialize SHAP LinearExplainer.")
        bg_transformed = self.preprocessor.transform(background_df[ALL_MODEL_FEATURES])
        return shap.LinearExplainer(self.estimator, bg_transformed)

    def _extract_positive_class_shap(self, X_transformed: np.ndarray) -> np.ndarray:
        shap_vals = self._explainer.shap_values(X_transformed)
        if isinstance(shap_vals, list):
            # Binary classifiers in older/RF SHAP return [class0, class1]
            arr = np.asarray(shap_vals[1] if len(shap_vals) > 1 else shap_vals[0])
        else:
            arr = np.asarray(shap_vals)
            if arr.ndim == 3:
                arr = arr[:, :, 1]
        return arr

    def _aggregate_to_original_features(self, shap_matrix: np.ndarray) -> pd.DataFrame:
        df_sub = pd.DataFrame(shap_matrix, columns=self.transformed_feature_names)
        grouped = pd.DataFrame(index=df_sub.index)
        for orig_col in ALL_MODEL_FEATURES:
            matched_cols = [
                c
                for c, mapped in zip(self.transformed_feature_names, self.original_feature_map, strict=False)
                if mapped == orig_col
            ]
            if matched_cols:
                grouped[orig_col] = df_sub[matched_cols].sum(axis=1)
        return grouped

    def global_importance(self, df_features: pd.DataFrame, top_n: int = 12) -> List[Dict[str, Any]]:
        """Compute global mean |SHAP| importance ranked across the evaluated dataset."""
        X_feat = df_features[ALL_MODEL_FEATURES]
        X_trans = self.preprocessor.transform(X_feat)
        shap_arr = self._extract_positive_class_shap(X_trans)
        agg = self._aggregate_to_original_features(shap_arr)

        mean_abs = agg.abs().mean(axis=0).sort_values(ascending=False).head(top_n)
        return [
            {
                "feature": feat,
                "label": FEATURE_LABELS.get(feat, feat),
                "mean_abs_shap": round(float(val), 4),
            }
            for feat, val in mean_abs.items()
        ]

    def explain_customers(
        self,
        df_raw_or_featured: pd.DataFrame,
        top_k: int = 5,
    ) -> List[List[Dict[str, Any]]]:
        """Compute top-k positive/negative SHAP drivers per row."""
        featured = (
            df_raw_or_featured
            if all(c in df_raw_or_featured.columns for c in ALL_MODEL_FEATURES)
            else engineer_telco_features(df_raw_or_featured)
        )
        X_feat = featured[ALL_MODEL_FEATURES]
        X_trans = self.preprocessor.transform(X_feat)
        shap_arr = self._extract_positive_class_shap(X_trans)
        agg = self._aggregate_to_original_features(shap_arr)

        explanations: List[List[Dict[str, Any]]] = []
        for row_idx in range(len(agg)):
            row_shap = agg.iloc[row_idx]
            sorted_feats = row_shap.reindex(row_shap.abs().sort_values(ascending=False).index).head(top_k)
            row_items: List[Dict[str, Any]] = []
            raw_row = featured.iloc[row_idx]
            for feat, shap_val in sorted_feats.items():
                val = raw_row.get(feat, "")
                if isinstance(val, (np.floating, float)):
                    val_display = round(float(val), 2)
                elif isinstance(val, (np.integer, int)):
                    val_display = int(val)
                else:
                    val_display = str(val)

                row_items.append(
                    {
                        "feature": feat,
                        "label": FEATURE_LABELS.get(feat, feat),
                        "value": val_display,
                        "shap_value": round(float(shap_val), 4),
                        "direction": "increases_risk" if shap_val >= 0 else "decreases_risk",
                    }
                )
            explanations.append(row_items)
        return explanations


def recommend_retention_focus(
    row: Dict[str, Any] | pd.Series,
    churn_prob: float,
    top_drivers: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, str]:
    """Derive suggested retention focus and action from risk tier and customer attributes."""
    if churn_prob < 0.30:
        return {
            "suggested_focus": "Loyalty & Upsell",
            "suggested_action": "Loyalty rewards & multi-service bundle upsell",
        }

    driver_names = {d["feature"] for d in (top_drivers or []) if d.get("direction") == "increases_risk"}
    contract = str(row.get("Contract", ""))
    tech_support = str(row.get("TechSupport", ""))
    online_sec = str(row.get("OnlineSecurity", ""))
    payment = str(row.get("PaymentMethod", ""))
    tenure = int(row.get("tenure", 0) or 0)

    if contract == "Month-to-month" or "Contract" in driver_names or "is_month_to_month" in driver_names:
        return {
            "suggested_focus": "Contract",
            "suggested_action": "Contract renewal offer (1-year / 2-year discount)",
        }
    if (tech_support == "No" or online_sec == "No") and str(row.get("InternetService", "No")) != "No":
        return {
            "suggested_focus": "Support & Security",
            "suggested_action": "Complimentary Tech Support & Online Security trial",
        }
    if "Electronic check" in payment or "PaymentMethod" in driver_names:
        return {
            "suggested_focus": "Billing & Auto-Pay",
            "suggested_action": "Auto-pay enrollment cashback & billing review",
        }
    if tenure <= 6:
        return {
            "suggested_focus": "Onboarding",
            "suggested_action": "Personal retention call & onboarding check-in",
        }
    if churn_prob >= 0.70:
        return {
            "suggested_focus": "Executive Retention",
            "suggested_action": "Personal retention call with tailored tariff optimization",
        }
    return {
        "suggested_focus": "Engagement",
        "suggested_action": "Targeted customer engagement & plan review email",
    }
