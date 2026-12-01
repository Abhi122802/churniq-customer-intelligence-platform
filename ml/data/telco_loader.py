"""Telco Customer Churn dataset loader, schema validator, and cleaner."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Tuple

import pandas as pd

RAW_TELCO_COLUMNS = [
    "customerID",
    "gender",
    "SeniorCitizen",
    "Partner",
    "Dependents",
    "tenure",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
    "MonthlyCharges",
    "TotalCharges",
    "Churn",
]

DEFAULT_RAW_PATH = Path("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")
DEFAULT_PROCESSED_PATH = Path("data/processed/telco_churn_clean.csv")


@dataclass
class DataAuditReport:
    """Summary of raw dataset ingestion, validation, and cleaning actions."""

    raw_rows: int
    clean_rows: int
    duplicates_removed: int
    total_charges_coerced_nulls: int
    missing_values_by_column: Dict[str, int]
    churn_count: int
    churn_rate: float
    status: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def validate_telco_schema(df: pd.DataFrame) -> None:
    """Verify all expected IBM Telco columns are present."""
    missing = [col for col in RAW_TELCO_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required Telco columns: {missing}")


def clean_telco_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, DataAuditReport]:
    """
    Validate, deduplicate, and clean the IBM Telco Customer Churn DataFrame.

    - Strips leading/trailing whitespace from string columns.
    - Deduplicates on `customerID`.
    - Coerces `TotalCharges` to numeric; preserves a `total_charges_was_missing`
      indicator before imputing 0.0 for zero-tenure customers (or median otherwise).
    - Normalizes `SeniorCitizen` to int (0/1) and `Churn` to `churn` (0/1).
    """
    validate_telco_schema(df)
    cleaned = df.copy()

    # Strip whitespace in object columns
    for col in cleaned.select_dtypes(include=["object", "string"]).columns:
        cleaned[col] = cleaned[col].astype(str).str.strip()

    raw_rows = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["customerID"], keep="first").reset_index(drop=True)
    duplicates_removed = raw_rows - len(cleaned)

    # Coerce TotalCharges (IBM Telco has 11 blank strings for tenure=0 customers)
    cleaned["TotalCharges"] = pd.to_numeric(
        cleaned["TotalCharges"].replace({"": None, "nan": None, "None": None}),
        errors="coerce",
    )
    coerced_nulls = int(cleaned["TotalCharges"].isna().sum())
    cleaned["total_charges_was_missing"] = cleaned["TotalCharges"].isna().astype(int)

    # Impute 0.0 when tenure == 0, else median of non-null TotalCharges
    zero_tenure_mask = cleaned["TotalCharges"].isna() & (pd.to_numeric(cleaned["tenure"], errors="coerce").fillna(0) == 0)
    cleaned.loc[zero_tenure_mask, "TotalCharges"] = 0.0
    if cleaned["TotalCharges"].isna().any():
        cleaned["TotalCharges"] = cleaned["TotalCharges"].fillna(float(cleaned["TotalCharges"].median()))

    # Numeric conversions & bounds checks
    cleaned["SeniorCitizen"] = pd.to_numeric(cleaned["SeniorCitizen"], errors="coerce").fillna(0).astype(int)
    cleaned["tenure"] = pd.to_numeric(cleaned["tenure"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    cleaned["MonthlyCharges"] = pd.to_numeric(cleaned["MonthlyCharges"], errors="coerce").fillna(0.0).clip(lower=0.0).astype(float)
    cleaned["TotalCharges"] = cleaned["TotalCharges"].clip(lower=0.0).astype(float)

    # Binary target
    if cleaned["Churn"].isin(["Yes", "No"]).all():
        cleaned["churn"] = (cleaned["Churn"] == "Yes").astype(int)
    else:
        cleaned["churn"] = pd.to_numeric(cleaned["Churn"], errors="coerce").fillna(0).astype(int)

    missing_summary = {col: int(cleaned[col].isna().sum()) for col in cleaned.columns if cleaned[col].isna().sum() > 0}
    churn_count = int(cleaned["churn"].sum())
    churn_rate = round(float(cleaned["churn"].mean()), 4) if len(cleaned) > 0 else 0.0

    report = DataAuditReport(
        raw_rows=raw_rows,
        clean_rows=len(cleaned),
        duplicates_removed=duplicates_removed,
        total_charges_coerced_nulls=coerced_nulls,
        missing_values_by_column=missing_summary,
        churn_count=churn_count,
        churn_rate=churn_rate,
        status="PASSED",
    )
    return cleaned, report


def load_and_clean_telco_data(
    raw_path: Path | str = DEFAULT_RAW_PATH,
    processed_path: Path | str | None = DEFAULT_PROCESSED_PATH,
) -> Tuple[pd.DataFrame, DataAuditReport]:
    """Load raw Telco CSV, clean it, optionally persist processed CSV, and return DataFrame + audit."""
    raw_file = Path(raw_path)
    if not raw_file.exists():
        raise FileNotFoundError(f"Telco raw dataset not found at: {raw_file}")

    df_raw = pd.read_csv(raw_file)
    df_clean, report = clean_telco_dataframe(df_raw)

    if processed_path is not None:
        out_file = Path(processed_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        df_clean.to_csv(out_file, index=False)

    return df_clean, report
