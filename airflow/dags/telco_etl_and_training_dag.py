"""Airflow DAG: IBM Telco Data Ingestion, Cleaning, Feature Engineering & Multi-Model Training."""
from __future__ import annotations

from datetime import datetime, timedelta

try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator

    AIRFLOW_AVAILABLE = True
except ImportError:
    AIRFLOW_AVAILABLE = False


def task_ingest_and_clean(**_kwargs):
    from ml.data.telco_loader import load_and_clean_telco_data

    _, audit = load_and_clean_telco_data()
    return audit.to_dict()


def task_train_and_log_mlflow(**_kwargs):
    from ml.training.train_pipeline import run_training_pipeline

    report = run_training_pipeline()
    return {
        "champion_model": report["champion_model"],
        "model_version": report["model_version"],
    }


def task_refresh_database(**_kwargs):
    from app.database.seed import seed_database_if_empty

    return seed_database_if_empty(force=False)


if AIRFLOW_AVAILABLE:
    default_args = {
        "owner": "churn-intelligence",
        "depends_on_past": False,
        "start_date": datetime(2026, 1, 1),
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    }

    with DAG(
        dag_id="telco_etl_and_training_dag",
        default_args=default_args,
        description="Clean IBM Telco dataset, train 5 churn models, compute SHAP/K-Means, log to MLflow",
        schedule_interval="@weekly",
        catchup=False,
        tags=["telco", "etl", "mlflow", "training"],
    ) as dag:
        t1 = PythonOperator(task_id="ingest_and_clean_telco", python_callable=task_ingest_and_clean)
        t2 = PythonOperator(task_id="train_models_and_shap", python_callable=task_train_and_log_mlflow)
        t3 = PythonOperator(task_id="sync_postgres_warehouse", python_callable=task_refresh_database)

        t1 >> t2 >> t3
