"""End-to-end Telco Churn ML experimentation, evaluation, SHAP, segmentation, and MLflow pipeline."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from ml.data.telco_loader import DEFAULT_PROCESSED_PATH, DEFAULT_RAW_PATH, load_and_clean_telco_data
from ml.evaluation.metrics import (
    bootstrap_metric_ci,
    classify_risk_band,
    compute_calibration_comparison,
    compute_classification_metrics,
    compute_threshold_sweep,
    evaluate_by_slice,
    find_cost_optimal_threshold,
)
from ml.explainability.shap_explainer import TelcoShapExplainer
from ml.features.telco_features import (
    ALL_MODEL_FEATURES,
    build_telco_preprocessor,
    engineer_telco_features,
)
from ml.monitoring.drift_detector import (
    DataDriftDetector,
    MONITORED_TELCO_CATEGORICAL_FEATURES,
    MONITORED_TELCO_NUMERIC_FEATURES,
)
from ml.segmentation.customer_segments import TelcoCustomerSegmentation

ARTIFACTS_DIR = Path("ml/models/artifacts")


def build_candidate_models(scale_pos_weight: float) -> Dict[str, Any]:
    """Return the 5 candidate classifiers required by the specification."""
    return {
        "Logistic Regression": LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            C=0.5,
            random_state=42,
        ),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=6,
            min_samples_leaf=25,
            class_weight="balanced",
            random_state=42,
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=250,
            max_depth=10,
            min_samples_leaf=10,
            class_weight="balanced",
            n_jobs=-1,
            random_state=42,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=250,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            reg_lambda=2.0,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=42,
        ),
        "LightGBM": LGBMClassifier(
            n_estimators=250,
            max_depth=5,
            learning_rate=0.05,
            num_leaves=24,
            subsample=0.85,
            colsample_bytree=0.85,
            reg_lambda=2.0,
            class_weight="balanced",
            verbose=-1,
            random_state=42,
        ),
    }


def run_training_pipeline(
    raw_path: Path | str = DEFAULT_RAW_PATH,
    processed_path: Path | str = DEFAULT_PROCESSED_PATH,
    artifacts_dir: Path | str = ARTIFACTS_DIR,
    mlflow_tracking_uri: str = "file:./mlruns",
    experiment_name: str = "telco_churn_prediction",
) -> Dict[str, Any]:
    """
    Execute the complete leak-free Telco churn training & evaluation pipeline.

    Splits cleaned data 70% train / 15% validation / 15% test (stratified), fits
    all preprocessing exclusively on train, evaluates 5 models, computes SHAP +
    K-Means segmentation + drift baseline, logs to MLflow, and saves artifacts.
    """
    out_dir = Path(artifacts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load & Clean Dataset
    df_clean, audit_report = load_and_clean_telco_data(raw_path=raw_path, processed_path=processed_path)
    df_featured = engineer_telco_features(df_clean)

    X = df_featured[ALL_MODEL_FEATURES].copy()
    y = df_featured["churn"].astype(int).values

    # Stratified 70% Train / 15% Val / 15% Test
    X_train, X_temp, y_train, y_temp, idx_train, idx_temp = train_test_split(
        X,
        y,
        df_featured.index,
        test_size=0.30,
        stratify=y,
        random_state=42,
    )
    X_val, X_test, y_val, y_test, idx_val, idx_test = train_test_split(
        X_temp,
        y_temp,
        idx_temp,
        test_size=0.50,
        stratify=y_temp,
        random_state=42,
    )

    neg_count = int((y_train == 0).sum())
    pos_count = int((y_train == 1).sum())
    scale_pos_weight = round(neg_count / max(1, pos_count), 3)

    # Configure MLflow
    mlflow.set_tracking_uri(mlflow_tracking_uri)
    mlflow.set_experiment(experiment_name)

    candidates = build_candidate_models(scale_pos_weight=scale_pos_weight)
    trained_pipelines: Dict[str, Pipeline] = {}
    model_comparisons: list[Dict[str, Any]] = []

    best_model_name = ""
    best_val_score = -1.0
    best_threshold = 0.50

    for model_name, estimator in candidates.items():
        t0 = time.perf_counter()
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_telco_preprocessor()),
                ("classifier", estimator),
            ]
        )
        pipeline.fit(X_train, y_train)
        train_seconds = round(time.perf_counter() - t0, 3)

        val_probs = pipeline.predict_proba(X_val)[:, 1]
        test_probs = pipeline.predict_proba(X_test)[:, 1]

        # Tune decision threshold on validation set ONLY
        threshold_info = find_cost_optimal_threshold(y_val, val_probs)
        val_metrics = compute_classification_metrics(y_val, val_probs, threshold=0.50)
        test_metrics = compute_classification_metrics(y_test, test_probs, threshold=0.50)
        test_metrics_tuned = compute_classification_metrics(
            y_test, test_probs, threshold=threshold_info["optimal_threshold"]
        )

        roc_ci = bootstrap_metric_ci(y_test, test_probs, roc_auc_score, n_bootstraps=250)
        pr_ci = bootstrap_metric_ci(y_test, test_probs, average_precision_score, n_bootstraps=250)

        with mlflow.start_run(run_name=model_name):
            mlflow.log_param("model_name", model_name)
            mlflow.log_param("train_rows", len(X_train))
            mlflow.log_param("val_rows", len(X_val))
            mlflow.log_param("test_rows", len(X_test))
            mlflow.log_metric("val_roc_auc", val_metrics["roc_auc"])
            mlflow.log_metric("val_pr_auc", val_metrics["pr_auc"])
            mlflow.log_metric("test_roc_auc", test_metrics["roc_auc"])
            mlflow.log_metric("test_pr_auc", test_metrics["pr_auc"])
            mlflow.log_metric("test_f1_score", test_metrics["f1_score"])
            mlflow.log_metric("test_precision", test_metrics["precision"])
            mlflow.log_metric("test_recall", test_metrics["recall"])
            mlflow.log_metric("test_accuracy", test_metrics["accuracy"])
            mlflow.log_metric("test_brier_score", test_metrics["brier_score"])
            mlflow.sklearn.log_model(pipeline, artifact_path="model")

        record = {
            "model_name": model_name,
            "is_champion": False,
            "train_time_seconds": train_seconds,
            "validation": val_metrics,
            "test": test_metrics,
            "test_cost_tuned": test_metrics_tuned,
            "cost_optimal_threshold": threshold_info["optimal_threshold"],
            "test_roc_auc_95ci": list(roc_ci),
            "test_pr_auc_95ci": list(pr_ci),
        }
        model_comparisons.append(record)
        trained_pipelines[model_name] = pipeline

        # Composite selection on validation ROC-AUC + PR-AUC
        composite_val = 0.5 * val_metrics["roc_auc"] + 0.5 * val_metrics["pr_auc"]
        if composite_val > best_val_score:
            best_val_score = composite_val
            best_model_name = model_name
            best_threshold = threshold_info["optimal_threshold"]

    # Mark champion
    for rec in model_comparisons:
        if rec["model_name"] == best_model_name:
            rec["is_champion"] = True

    champion_pipeline = trained_pipelines[best_model_name]
    champion_val_probs = champion_pipeline.predict_proba(X_val)[:, 1]
    champion_test_probs = champion_pipeline.predict_proba(X_test)[:, 1]

    # Calibration comparison (Platt & Isotonic fitted on validation ONLY) & Threshold sweep
    calibration_comparison = compute_calibration_comparison(
        y_val=y_val,
        val_probs=champion_val_probs,
        y_test=y_test,
        test_probs=champion_test_probs,
    )
    threshold_sweep = compute_threshold_sweep(
        y_true=y_test,
        y_prob=champion_test_probs,
        fn_cost=2000.0,
        fp_cost=250.0,
        retention_lift=0.35,
    )

    # Slice-based error analysis on test split for Champion model
    test_featured = df_featured.loc[idx_test].copy()
    slice_analysis = {
        "Contract": evaluate_by_slice(test_featured, y_test, champion_test_probs, "Contract"),
        "InternetService": evaluate_by_slice(test_featured, y_test, champion_test_probs, "InternetService"),
        "tenure_band": evaluate_by_slice(test_featured, y_test, champion_test_probs, "tenure_band"),
    }

    # Global SHAP feature importance on test set (or capped sample for speed)
    shap_explainer = TelcoShapExplainer(champion_pipeline, background_df=X_train.sample(min(250, len(X_train)), random_state=42))
    shap_sample_df = X_test.sample(min(500, len(X_test)), random_state=42)
    global_feature_importance = shap_explainer.global_importance(shap_sample_df, top_n=12)

    # Fit Customer Segmentation
    seg_model = TelcoCustomerSegmentation(k_range=(3, 5), random_state=42)
    df_segmented, segmentation_summary = seg_model.fit_transform(df_featured)

    # Drift baseline & test slice check (numeric + categorical + prediction score)
    drift_detector = DataDriftDetector()
    train_probs = champion_pipeline.predict_proba(X_train)[:, 1]
    baseline_cols = MONITORED_TELCO_NUMERIC_FEATURES + MONITORED_TELCO_CATEGORICAL_FEATURES
    baseline_train = df_featured.loc[idx_train, baseline_cols].copy()
    baseline_train["predicted_prob"] = train_probs
    test_current = df_featured.loc[idx_test, baseline_cols].copy()
    test_current["predicted_prob"] = champion_test_probs

    drift_report = drift_detector.detect_feature_drift(
        baseline_train,
        test_current,
        MONITORED_TELCO_NUMERIC_FEATURES,
    )
    categorical_drift_report = drift_detector.detect_categorical_drift(
        baseline_train,
        test_current,
        MONITORED_TELCO_CATEGORICAL_FEATURES,
    )
    prediction_drift_report = drift_detector.detect_prediction_drift(
        train_probs,
        champion_test_probs,
    )

    # Score all customers & compute risk distribution summary
    all_probs = champion_pipeline.predict_proba(X)[:, 1]
    risk_counts = {"Low": 0, "Medium": 0, "High": 0}
    for p in all_probs:
        risk_counts[classify_risk_band(float(p))] += 1

    model_version = f"v1.0.0-{datetime.now(timezone.utc).strftime('%Y%m%d')}"
    trained_at = datetime.now(timezone.utc).isoformat()

    # Persist artifacts
    joblib.dump(champion_pipeline, out_dir / "champion_pipeline.joblib")
    joblib.dump(seg_model, out_dir / "segmentation.joblib")
    joblib.dump(X_train.sample(min(250, len(X_train)), random_state=42), out_dir / "shap_background.joblib")

    baseline_train.to_parquet(out_dir / "drift_baseline.parquet", index=False)
    pd.DataFrame({"y_true": y_test.astype(int), "y_prob": champion_test_probs.astype(float)}).to_parquet(
        out_dir / "test_eval_predictions.parquet", index=False
    )

    report = {
        "model_version": model_version,
        "trained_at": trained_at,
        "champion_model": best_model_name,
        "risk_thresholds": {"low_max": 0.30, "high_min": 0.70},
        "cost_optimal_threshold": best_threshold,
        "dataset_audit": audit_report.to_dict(),
        "splits": {
            "train_rows": int(len(X_train)),
            "val_rows": int(len(X_val)),
            "test_rows": int(len(X_test)),
            "positive_class_rate": round(float(y.mean()), 4),
        },
        "model_comparisons": model_comparisons,
        "calibration_comparison": calibration_comparison,
        "threshold_sweep": threshold_sweep,
        "global_feature_importance": global_feature_importance,
        "slice_analysis": slice_analysis,
        "segmentation": segmentation_summary,
        "drift_report": drift_report,
        "categorical_drift_report": categorical_drift_report,
        "prediction_drift_report": prediction_drift_report,
        "portfolio_risk_distribution": risk_counts,
        "version_history": [
            {
                "version": model_version,
                "algorithm": best_model_name,
                "roc_auc": next(m["test"]["roc_auc"] for m in model_comparisons if m["model_name"] == best_model_name),
                "pr_auc": next(m["test"]["pr_auc"] for m in model_comparisons if m["model_name"] == best_model_name),
                "f1_score": next(m["test"]["f1_score"] for m in model_comparisons if m["model_name"] == best_model_name),
                "status": "Production",
                "trained_at": trained_at,
            }
        ],
    }

    with open(out_dir / "model_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


if __name__ == "__main__":
    summary = run_training_pipeline()
    print(f"Champion model: {summary['champion_model']} (version {summary['model_version']})")
    for m in summary["model_comparisons"]:
        t = m["test"]
        tag = " [CHAMPION]" if m["is_champion"] else ""
        print(
            f"  - {m['model_name']}{tag}: ROC-AUC={t['roc_auc']:.4f}, PR-AUC={t['pr_auc']:.4f}, "
            f"F1={t['f1_score']:.4f}, Precision={t['precision']:.4f}, Recall={t['recall']:.4f}"
        )
