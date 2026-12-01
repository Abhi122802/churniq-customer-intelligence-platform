"""Classification evaluation, calibration, threshold sweep, bootstrap CIs, and risk helpers."""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)


def classify_risk_band(
    probability: float,
    low_max: float = 0.30,
    high_min: float = 0.70,
) -> str:
    """
    Categorize churn probability into configurable Low / Medium / High risk tiers.
    Default thresholds: 0-30% Low, 31-70% Medium, 71-100% High.
    """
    if probability >= high_min:
        return "High"
    if probability > low_max:
        return "Medium"
    return "Low"


def compute_ece_mce(
    y_true: np.ndarray | pd.Series,
    y_prob: np.ndarray,
    n_bins: int = 10,
) -> Tuple[float, float]:
    """Compute Expected Calibration Error (ECE) and Maximum Calibration Error (MCE)."""
    y_t = np.asarray(y_true).astype(int)
    y_p = np.clip(np.asarray(y_prob).astype(float), 0.0, 1.0)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    mce = 0.0
    n = max(1, len(y_t))

    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (y_p >= lo) & (y_p <= hi)
        else:
            mask = (y_p >= lo) & (y_p < hi)
        if not np.any(mask):
            continue
        bin_acc = float(np.mean(y_t[mask]))
        bin_conf = float(np.mean(y_p[mask]))
        diff = abs(bin_acc - bin_conf)
        ece += (float(np.sum(mask)) / n) * diff
        mce = max(mce, diff)

    return round(float(ece), 4), round(float(mce), 4)


def compute_classification_metrics(
    y_true: np.ndarray | pd.Series,
    y_prob: np.ndarray,
    threshold: float = 0.50,
    n_calibration_bins: int = 10,
) -> Dict[str, Any]:
    """Compute comprehensive binary classification, confusion matrix, and calibration metrics."""
    y_true_arr = np.asarray(y_true).astype(int)
    y_prob_arr = np.clip(np.asarray(y_prob).astype(float), 1e-6, 1.0 - 1e-6)
    y_pred = (y_prob_arr >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_true_arr, y_pred, labels=[0, 1]).ravel()
    frac_pos, mean_pred = calibration_curve(
        y_true_arr,
        y_prob_arr,
        n_bins=min(n_calibration_bins, max(2, len(np.unique(y_prob_arr)))),
        strategy="uniform",
    )
    ece, mce = compute_ece_mce(y_true_arr, y_prob_arr, n_bins=n_calibration_bins)

    return {
        "threshold": round(float(threshold), 4),
        "accuracy": round(float(accuracy_score(y_true_arr, y_pred)), 4),
        "precision": round(float(precision_score(y_true_arr, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true_arr, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true_arr, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true_arr, y_prob_arr)), 4),
        "pr_auc": round(float(average_precision_score(y_true_arr, y_prob_arr)), 4),
        "brier_score": round(float(brier_score_loss(y_true_arr, y_prob_arr)), 4),
        "log_loss": round(float(log_loss(y_true_arr, y_prob_arr)), 4),
        "ece": ece,
        "mce": mce,
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
        "calibration_curve": [
            {
                "bin_index": idx + 1,
                "mean_predicted_prob": round(float(mp), 4),
                "fraction_of_positives": round(float(fp_val), 4),
            }
            for idx, (mp, fp_val) in enumerate(zip(mean_pred, frac_pos, strict=False))
        ],
    }


def compute_calibration_comparison(
    y_val: np.ndarray | pd.Series,
    val_probs: np.ndarray,
    y_test: np.ndarray | pd.Series,
    test_probs: np.ndarray,
) -> Dict[str, Any]:
    """
    Fit Platt Scaling (sigmoid) and Isotonic Regression calibrators exclusively on
    validation predictions and compare calibration quality on held-out test predictions.
    """
    yv = np.asarray(y_val).astype(int)
    pv = np.clip(np.asarray(val_probs).astype(float), 1e-6, 1.0 - 1e-6)
    yt = np.asarray(y_test).astype(int)
    pt = np.clip(np.asarray(test_probs).astype(float), 1e-6, 1.0 - 1e-6)

    # Platt Scaling (logistic regression on log-odds / validation probs)
    platt = LogisticRegression(C=1.0, solver="lbfgs")
    platt.fit(pv.reshape(-1, 1), yv)
    pt_platt = np.clip(platt.predict_proba(pt.reshape(-1, 1))[:, 1], 1e-6, 1.0 - 1e-6)

    # Isotonic Regression
    iso = IsotonicRegression(out_of_bounds="clip")
    iso.fit(pv, yv)
    pt_iso = np.clip(iso.predict(pt), 1e-6, 1.0 - 1e-6)

    variants = {
        "Uncalibrated": pt,
        "Platt Scaling (Sigmoid)": pt_platt,
        "Isotonic Regression": pt_iso,
    }
    summaries: List[Dict[str, Any]] = []
    curves_by_method: Dict[str, List[Dict[str, float]]] = {}

    for method_name, probs in variants.items():
        ece, mce = compute_ece_mce(yt, probs, n_bins=10)
        brier = float(brier_score_loss(yt, probs))
        ll = float(log_loss(yt, probs))
        roc = float(roc_auc_score(yt, probs))
        frac_pos, mean_pred = calibration_curve(yt, probs, n_bins=10, strategy="uniform")
        summaries.append(
            {
                "method": method_name,
                "brier_score": round(brier, 4),
                "log_loss": round(ll, 4),
                "ece": ece,
                "mce": mce,
                "roc_auc": round(roc, 4),
            }
        )
        curves_by_method[method_name] = [
            {
                "mean_predicted_prob": round(float(mp), 4),
                "fraction_of_positives": round(float(fp_v), 4),
            }
            for mp, fp_v in zip(mean_pred, frac_pos, strict=False)
        ]

    best_method = min(summaries, key=lambda x: x["brier_score"])["method"]
    return {
        "recommended_calibrator": best_method,
        "summary": summaries,
        "curves": curves_by_method,
    }


def compute_threshold_sweep(
    y_true: np.ndarray | pd.Series,
    y_prob: np.ndarray,
    fn_cost: float = 2000.0,
    fp_cost: float = 250.0,
    retention_lift: float = 0.35,
) -> Dict[str, Any]:
    """
    Sweep probability thresholds [0.10..0.90] to evaluate precision/recall trade-off,
    contact volume, expected intervention cost, and net retention value (INR).
    """
    y_t = np.asarray(y_true).astype(int)
    y_p = np.asarray(y_prob).astype(float)
    n = max(1, len(y_t))
    baseline_churn_loss = float(np.sum(y_t == 1) * fn_cost)

    rows: List[Dict[str, Any]] = []
    best_cost = float("inf")
    best_cost_thresh = 0.50
    best_f1 = -1.0
    best_f1_thresh = 0.50
    best_net_savings = -float("inf")
    best_roi_thresh = 0.50

    for th in np.round(np.linspace(0.10, 0.90, 17), 2):
        preds = (y_p >= th).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_t, preds, labels=[0, 1]).ravel()
        prec = float(precision_score(y_t, preds, zero_division=0))
        rec = float(recall_score(y_t, preds, zero_division=0))
        f1 = float(f1_score(y_t, preds, zero_division=0))
        acc = float(accuracy_score(y_t, preds))
        fpr = float(fp / max(1, fp + tn))
        flagged_pct = float((tp + fp) / n * 100.0)

        # Business cost = missed churners * fn_cost + false alarms * fp_cost
        total_cost = float(fn * fn_cost + fp * fp_cost)
        # Net retention value = saved revenue from true churners reached minus outreach cost on all flagged
        saved_churners = float(tp * retention_lift)
        gross_saved = saved_churners * fn_cost
        outreach_spend = float((tp + fp) * fp_cost)
        net_savings = gross_saved - outreach_spend

        if total_cost < best_cost:
            best_cost = total_cost
            best_cost_thresh = float(th)
        if f1 > best_f1:
            best_f1 = f1
            best_f1_thresh = float(th)
        if net_savings > best_net_savings:
            best_net_savings = net_savings
            best_roi_thresh = float(th)

        rows.append(
            {
                "threshold": float(th),
                "accuracy": round(acc, 4),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1_score": round(f1, 4),
                "fpr": round(fpr, 4),
                "flagged_pct": round(flagged_pct, 1),
                "tp": int(tp),
                "fp": int(fp),
                "fn": int(fn),
                "tn": int(tn),
                "total_cost_inr": round(total_cost, 2),
                "net_savings_inr": round(net_savings, 2),
            }
        )

    return {
        "fn_cost_inr": float(fn_cost),
        "fp_cost_inr": float(fp_cost),
        "retention_lift": float(retention_lift),
        "baseline_unmitigated_loss_inr": round(baseline_churn_loss, 2),
        "optimal_cost_threshold": best_cost_thresh,
        "optimal_f1_threshold": best_f1_thresh,
        "optimal_net_savings_threshold": best_roi_thresh,
        "sweep": rows,
    }


def bootstrap_metric_ci(
    y_true: np.ndarray | pd.Series,
    y_prob: np.ndarray,
    metric_fn: Callable[[np.ndarray, np.ndarray], float],
    n_bootstraps: int = 300,
    seed: int = 42,
) -> Tuple[float, float]:
    """Compute 95% bootstrap confidence interval for a probability-based metric."""
    rng = np.random.default_rng(seed)
    y_true_arr = np.asarray(y_true).astype(int)
    y_prob_arr = np.asarray(y_prob).astype(float)
    n = len(y_true_arr)
    scores: List[float] = []

    for _ in range(n_bootstraps):
        idx = rng.integers(0, n, size=n)
        y_b = y_true_arr[idx]
        if len(np.unique(y_b)) < 2:
            continue
        scores.append(float(metric_fn(y_b, y_prob_arr[idx])))

    if not scores:
        val = float(metric_fn(y_true_arr, y_prob_arr))
        return round(val, 4), round(val, 4)

    lower, upper = np.percentile(scores, [2.5, 97.5])
    return round(float(lower), 4), round(float(upper), 4)


def find_cost_optimal_threshold(
    y_true: np.ndarray | pd.Series,
    y_prob: np.ndarray,
    fn_cost: float = 2000.0,
    fp_cost: float = 250.0,
) -> Dict[str, float]:
    """
    Find probability threshold on validation data minimizing business intervention cost.
    Default costs (INR): False Negative (missed churner) = 2000, False Positive (retention offer) = 250.
    """
    y_true_arr = np.asarray(y_true).astype(int)
    y_prob_arr = np.asarray(y_prob).astype(float)
    best_threshold = 0.50
    best_cost = float("inf")

    for thresh in np.linspace(0.20, 0.80, 61):
        preds = (y_prob_arr >= thresh).astype(int)
        _, fp, fn, _ = confusion_matrix(y_true_arr, preds, labels=[0, 1]).ravel()
        total_cost = float(fn * fn_cost + fp * fp_cost)
        if total_cost < best_cost:
            best_cost = total_cost
            best_threshold = float(thresh)

    return {
        "optimal_threshold": round(best_threshold, 2),
        "validation_expected_cost_inr": round(best_cost, 2),
    }


def evaluate_by_slice(
    df_features: pd.DataFrame,
    y_true: np.ndarray | pd.Series,
    y_prob: np.ndarray,
    slice_col: str,
    threshold: float = 0.50,
) -> List[Dict[str, Any]]:
    """Perform slice-based error & discrimination analysis across subpopulations."""
    y_true_arr = np.asarray(y_true).astype(int)
    y_prob_arr = np.asarray(y_prob).astype(float)
    results: List[Dict[str, Any]] = []

    for slice_val, group in df_features.groupby(slice_col, observed=False):
        idx = df_features.index.get_indexer(group.index)
        y_s = y_true_arr[idx]
        p_s = y_prob_arr[idx]
        pred_s = (p_s >= threshold).astype(int)

        roc = float(roc_auc_score(y_s, p_s)) if len(np.unique(y_s)) > 1 else None
        results.append(
            {
                "slice_column": slice_col,
                "slice_value": str(slice_val),
                "sample_count": int(len(y_s)),
                "actual_churn_rate": round(float(y_s.mean()), 4),
                "predicted_avg_prob": round(float(p_s.mean()), 4),
                "f1_score": round(float(f1_score(y_s, pred_s, zero_division=0)), 4),
                "recall": round(float(recall_score(y_s, pred_s, zero_division=0)), 4),
                "roc_auc": round(roc, 4) if roc is not None else None,
            }
        )
    return results
