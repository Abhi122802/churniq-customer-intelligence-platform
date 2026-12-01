"""Leak-free Telco feature engineering and scikit-learn preprocessing builders."""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

SERVICE_COLUMNS: List[str] = [
    "PhoneService",
    "MultipleLines",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]

NUMERIC_FEATURES: List[str] = [
    "SeniorCitizen",
    "tenure",
    "MonthlyCharges",
    "TotalCharges",
    "total_charges_was_missing",
    "service_count",
    "has_internet",
    "has_security_support",
    "has_streaming",
    "avg_monthly_spend",
    "charge_delta",
    "is_auto_pay",
    "is_month_to_month",
    "contract_months",
]

ORDINAL_FEATURES: List[str] = [
    "Contract",
    "tenure_band",
    "monthly_charge_band",
]

ORDINAL_CATEGORIES: List[List[str]] = [
    ["Month-to-month", "One year", "Two year"],
    ["0-6m", "6-12m", "12-24m", "24-48m", "48m+"],
    ["Budget", "Standard", "Plus", "Premium"],
]

NOMINAL_FEATURES: List[str] = [
    "gender",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "PaperlessBilling",
    "PaymentMethod",
]

ALL_MODEL_FEATURES: List[str] = NUMERIC_FEATURES + ORDINAL_FEATURES + NOMINAL_FEATURES


def engineer_telco_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create deterministic, row-level engineered features strictly from observed Telco columns.
    Does not fabricate unavailable temporal or ticket columns and performs no dataset-wide fitting.
    """
    out = df.copy()

    # Ensure required numeric columns are clean even when called directly on a raw payload
    out["SeniorCitizen"] = pd.to_numeric(out["SeniorCitizen"], errors="coerce").fillna(0).astype(int)
    out["tenure"] = pd.to_numeric(out["tenure"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    out["MonthlyCharges"] = pd.to_numeric(out["MonthlyCharges"], errors="coerce").fillna(0.0).clip(lower=0.0).astype(float)
    out["TotalCharges"] = pd.to_numeric(out["TotalCharges"], errors="coerce").fillna(0.0).clip(lower=0.0).astype(float)
    if "total_charges_was_missing" not in out.columns:
        out["total_charges_was_missing"] = 0

    # Active add-on service count
    service_matrix = pd.DataFrame(
        {col: (out[col].astype(str) == "Yes").astype(int) for col in SERVICE_COLUMNS},
        index=out.index,
    )
    out["service_count"] = service_matrix.sum(axis=1).astype(int)
    out["has_internet"] = (out["InternetService"].astype(str) != "No").astype(int)
    out["has_security_support"] = (
        (out["OnlineSecurity"].astype(str) == "Yes") | (out["TechSupport"].astype(str) == "Yes")
    ).astype(int)
    out["has_streaming"] = (
        (out["StreamingTV"].astype(str) == "Yes") | (out["StreamingMovies"].astype(str) == "Yes")
    ).astype(int)

    # Spend consistency features
    tenure_safe = out["tenure"].replace(0, np.nan)
    out["avg_monthly_spend"] = np.where(
        out["tenure"] > 0,
        out["TotalCharges"] / tenure_safe,
        out["MonthlyCharges"],
    )
    out["avg_monthly_spend"] = np.nan_to_num(out["avg_monthly_spend"], nan=0.0).round(2)
    out["charge_delta"] = (out["MonthlyCharges"] - out["avg_monthly_spend"]).round(2)

    # Billing & contract commitments
    out["is_auto_pay"] = out["PaymentMethod"].astype(str).str.contains("automatic", case=False, na=False).astype(int)
    out["is_month_to_month"] = (out["Contract"].astype(str) == "Month-to-month").astype(int)
    contract_month_map: Dict[str, int] = {"Month-to-month": 1, "One year": 12, "Two year": 24}
    out["contract_months"] = out["Contract"].map(contract_month_map).fillna(1).astype(int)

    # Business bands (deterministic fixed cutoffs, no target/data leakage)
    out["tenure_band"] = pd.cut(
        out["tenure"],
        bins=[-1, 6, 12, 24, 48, 10_000],
        labels=["0-6m", "6-12m", "12-24m", "24-48m", "48m+"],
    ).astype(str)

    out["monthly_charge_band"] = pd.cut(
        out["MonthlyCharges"],
        bins=[-1.0, 35.0, 70.0, 95.0, 1_000_000.0],
        labels=["Budget", "Standard", "Plus", "Premium"],
    ).astype(str)

    return out


def build_telco_preprocessor() -> ColumnTransformer:
    """
    Build an unfitted ColumnTransformer for Telco features.
    Must be fitted ONLY on training splits inside an sklearn Pipeline.
    """
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            (
                "ord",
                OrdinalEncoder(
                    categories=ORDINAL_CATEGORIES,
                    handle_unknown="use_encoded_value",
                    unknown_value=-1,
                ),
                ORDINAL_FEATURES,
            ),
            (
                "nom",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                NOMINAL_FEATURES,
            ),
        ],
        remainder="drop",
        verbose_feature_names_out=True,
    )


def map_transformed_feature_to_original(transformed_name: str) -> str:
    """Map a ColumnTransformer output feature name back to its original business feature."""
    if transformed_name.startswith("num__"):
        return transformed_name.removeprefix("num__")
    if transformed_name.startswith("ord__"):
        return transformed_name.removeprefix("ord__")
    if transformed_name.startswith("nom__"):
        raw = transformed_name.removeprefix("nom__")
        for orig in sorted(NOMINAL_FEATURES, key=len, reverse=True):
            if raw.startswith(f"{orig}_"):
                return orig
        return raw
    return transformed_name


def extract_feature_matrix_and_target(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Engineer features and return (X, y) for supervised churn training."""
    featured = engineer_telco_features(df)
    X = featured[ALL_MODEL_FEATURES].copy()
    y = featured["churn"].astype(int)
    return X, y
