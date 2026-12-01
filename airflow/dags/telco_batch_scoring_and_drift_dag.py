"""Airflow DAG: Daily Batch Churn Scoring & PSI/KS Data Drift Monitoring."""
from __future__ import annotations

from datetime import datetime, timedelta

try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator

    AIRFLOW_AVAILABLE = True
except ImportError:
    AIRFLOW_AVAILABLE = False


def task_batch_score_active_customers(**_kwargs):
    import pandas as pd
    from ml.inference.predictor import ChurnPredictorService

    df = pd.read_csv("data/processed/telco_churn_clean.csv").head(500)
    predictor = ChurnPredictorService()
    results = predictor.predict_batch(df.to_dict(orient="records"))
    return {"scored_count": len(results)}


def task_check_feature_drift(**_kwargs):
    import pandas as pd
    from ml.monitoring.drift_detector import DataDriftDetector, MONITORED_TELCO_NUMERIC_FEATURES

    ref = pd.read_parquet("ml/models/artifacts/drift_baseline.parquet")
    curr = pd.read_csv("data/processed/telco_churn_clean.csv")
    from ml.features.telco_features import engineer_telco_features

    curr_feat = engineer_telco_features(curr)
    detector = DataDriftDetector()
    return detector.detect_feature_drift(ref, curr_feat, MONITORED_TELCO_NUMERIC_FEATURES)


if AIRFLOW_AVAILABLE:
    default_args = {
        "owner": "mlops",
        "depends_on_past": False,
        "start_date": datetime(2026, 1, 1),
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    }

    with DAG(
        dag_id="telco_batch_scoring_and_drift_dag",
        default_args=default_args,
        description="Runs scheduled Telco churn batch inference and PSI/KS drift monitoring",
        schedule_interval="@daily",
        catchup=False,
        tags=["telco", "inference", "monitoring", "drift"],
    ) as dag:
        score = PythonOperator(task_id="batch_score_customers", python_callable=task_batch_score_active_customers)
        drift = PythonOperator(task_id="detect_feature_drift", python_callable=task_check_feature_drift)

        score >> drift
