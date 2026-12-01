"""Advanced Statistical Data, Categorical & Prediction Drift Detection."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, ks_2samp, wasserstein_distance

MONITORED_TELCO_NUMERIC_FEATURES: List[str] = [
    "tenure",
    "MonthlyCharges",
    "TotalCharges",
    "service_count",
    "avg_monthly_spend",
]

MONITORED_TELCO_CATEGORICAL_FEATURES: List[str] = [
    "Contract",
    "InternetService",
    "PaymentMethod",
    "TechSupport",
]


class DataDriftDetector:
    """Computes PSI, 2-sample KS, Wasserstein, Chi-Square, and Prediction Score Drift."""

    def __init__(self, p_value_threshold: float = 0.05, psi_threshold: float = 0.20) -> None:
        self.p_value_threshold = p_value_threshold
        self.psi_threshold = psi_threshold

    def calculate_psi(self, reference: np.ndarray, current: np.ndarray, num_buckets: int = 10) -> float:
        """Calculate PSI using reference quantile bins with epsilon smoothing."""
        ref = np.asarray(reference, dtype=float)
        curr = np.asarray(current, dtype=float)
        if len(ref) == 0 or len(curr) == 0:
            return 0.0

        percentiles = np.linspace(0, 100, num_buckets + 1)
        buckets = np.unique(np.percentile(ref, percentiles))
        if len(buckets) < 2:
            return 0.0
        buckets[0] = -np.inf
        buckets[-1] = np.inf

        ref_counts, _ = np.histogram(ref, bins=buckets)
        curr_counts, _ = np.histogram(curr, bins=buckets)

        ref_pct = np.maximum(1e-4, ref_counts / max(1, len(ref)))
        curr_pct = np.maximum(1e-4, curr_counts / max(1, len(curr)))
        psi = float(np.sum((curr_pct - ref_pct) * np.log(curr_pct / ref_pct)))
        return round(psi, 4)

    def _histogram_comparison(
        self, ref: np.ndarray, curr: np.ndarray, num_bins: int = 8
    ) -> List[Dict[str, Any]]:
        lo = float(min(np.min(ref), np.min(curr)))
        hi = float(max(np.max(ref), np.max(curr)))
        if hi <= lo:
            return []
        edges = np.linspace(lo, hi, num_bins + 1)
        ref_cnt, _ = np.histogram(ref, bins=edges)
        curr_cnt, _ = np.histogram(curr, bins=edges)
        ref_pct = ref_cnt / max(1, len(ref)) * 100.0
        curr_pct = curr_cnt / max(1, len(curr)) * 100.0
        return [
            {
                "bin_label": f"{edges[i]:.0f}-{edges[i + 1]:.0f}",
                "baseline_pct": round(float(ref_pct[i]), 2),
                "current_pct": round(float(curr_pct[i]), 2),
            }
            for i in range(num_bins)
        ]

    def detect_feature_drift(
        self,
        baseline_df: pd.DataFrame,
        current_df: pd.DataFrame,
        numerical_features: List[str] | None = None,
    ) -> Dict[str, Any]:
        features = numerical_features or MONITORED_TELCO_NUMERIC_FEATURES
        details: List[Dict[str, Any]] = []
        drifted: List[str] = []

        for col in features:
            if col not in baseline_df.columns or col not in current_df.columns:
                continue
            ref_vals = pd.to_numeric(baseline_df[col], errors="coerce").dropna().values
            curr_vals = pd.to_numeric(current_df[col], errors="coerce").dropna().values
            if len(ref_vals) < 10 or len(curr_vals) < 10:
                continue

            ks_stat, p_val = ks_2samp(ref_vals, curr_vals)
            psi_val = self.calculate_psi(ref_vals, curr_vals)
            w_dist = float(wasserstein_distance(ref_vals, curr_vals))
            is_drifted = bool(psi_val >= self.psi_threshold or p_val < self.p_value_threshold)
            severity = (
                "High"
                if psi_val >= self.psi_threshold
                else ("Moderate" if psi_val >= 0.10 or p_val < self.p_value_threshold else "Healthy")
            )

            if is_drifted:
                drifted.append(col)

            details.append(
                {
                    "feature": col,
                    "ref_mean": round(float(np.mean(ref_vals)), 3),
                    "current_mean": round(float(np.mean(curr_vals)), 3),
                    "ref_std": round(float(np.std(ref_vals)), 3),
                    "current_std": round(float(np.std(curr_vals)), 3),
                    "wasserstein_distance": round(w_dist, 3),
                    "ks_statistic": round(float(ks_stat), 4),
                    "p_value": round(float(p_val), 4),
                    "psi": psi_val,
                    "severity": severity,
                    "drift_detected": is_drifted,
                    "histogram": self._histogram_comparison(ref_vals, curr_vals),
                }
            )

        overall_status = (
            "Drift Alert"
            if len(drifted) >= 2
            else ("Watch" if len(drifted) == 1 else "Healthy")
        )
        return {
            "status": overall_status,
            "drift_detected": len(drifted) > 0,
            "features_audited": len(details),
            "drifted_features": drifted,
            "feature_details": details,
        }

    def detect_categorical_drift(
        self,
        baseline_df: pd.DataFrame,
        current_df: pd.DataFrame,
        categorical_features: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Run Chi-Square & Total Variation Distance checks on categorical columns."""
        cols = categorical_features or MONITORED_TELCO_CATEGORICAL_FEATURES
        results: List[Dict[str, Any]] = []

        for col in cols:
            if col not in baseline_df.columns or col not in current_df.columns:
                continue
            ref_counts = baseline_df[col].astype(str).value_counts()
            curr_counts = current_df[col].astype(str).value_counts()
            categories = sorted(set(ref_counts.index).union(set(curr_counts.index)))
            if len(categories) < 2:
                continue

            ref_arr = np.array([ref_counts.get(cat, 0) for cat in categories], dtype=float)
            curr_arr = np.array([curr_counts.get(cat, 0) for cat in categories], dtype=float)
            ref_pct = np.maximum(1e-4, ref_arr / max(1.0, ref_arr.sum()))
            curr_pct = np.maximum(1e-4, curr_arr / max(1.0, curr_arr.sum()))

            psi = float(np.sum((curr_pct - ref_pct) * np.log(curr_pct / ref_pct)))
            tvd = float(0.5 * np.sum(np.abs(curr_pct - ref_pct)))
            contingency = np.vstack([ref_arr + 1e-6, curr_arr + 1e-6])
            chi2_stat, p_val, _, _ = chi2_contingency(contingency)

            is_drifted = bool(psi >= self.psi_threshold or p_val < self.p_value_threshold)
            severity = (
                "High"
                if psi >= self.psi_threshold
                else ("Moderate" if psi >= 0.10 or p_val < self.p_value_threshold else "Healthy")
            )

            results.append(
                {
                    "feature": col,
                    "chi2_statistic": round(float(chi2_stat), 3),
                    "p_value": round(float(p_val), 4),
                    "psi": round(psi, 4),
                    "tvd": round(tvd, 4),
                    "severity": severity,
                    "drift_detected": is_drifted,
                    "category_shares": [
                        {
                            "category": cat,
                            "baseline_pct": round(float(ref_arr[i] / max(1.0, ref_arr.sum()) * 100.0), 1),
                            "current_pct": round(float(curr_arr[i] / max(1.0, curr_arr.sum()) * 100.0), 1),
                        }
                        for i, cat in enumerate(categories)
                    ],
                }
            )
        return results

    def detect_prediction_drift(
        self,
        baseline_probs: np.ndarray,
        current_probs: np.ndarray,
    ) -> Dict[str, Any]:
        """Measure prediction score PSI, KS-test, and risk tier share shift."""
        ref = np.asarray(baseline_probs, dtype=float)
        curr = np.asarray(current_probs, dtype=float)
        if len(ref) < 10 or len(curr) < 10:
            return {"status": "Insufficient Data", "psi": 0.0, "p_value": 1.0}

        ks_stat, p_val = ks_2samp(ref, curr)
        psi_val = self.calculate_psi(ref, curr)

        def _tier_shares(arr: np.ndarray) -> Dict[str, float]:
            n = max(1, len(arr))
            return {
                "Low": round(float(np.sum(arr <= 0.30) / n * 100.0), 1),
                "Medium": round(float(np.sum((arr > 0.30) & (arr < 0.70)) / n * 100.0), 1),
                "High": round(float(np.sum(arr >= 0.70) / n * 100.0), 1),
            }

        ref_tiers = _tier_shares(ref)
        curr_tiers = _tier_shares(curr)
        is_drifted = bool(psi_val >= self.psi_threshold or p_val < self.p_value_threshold)

        return {
            "status": "Drift Alert" if psi_val >= self.psi_threshold else ("Watch" if is_drifted else "Healthy"),
            "drift_detected": is_drifted,
            "psi": psi_val,
            "ks_statistic": round(float(ks_stat), 4),
            "p_value": round(float(p_val), 4),
            "baseline_mean_prob": round(float(np.mean(ref)), 4),
            "current_mean_prob": round(float(np.mean(curr)), 4),
            "risk_tier_shift": [
                {"tier": t, "baseline_pct": ref_tiers[t], "current_pct": curr_tiers[t]}
                for t in ("Low", "Medium", "High")
            ],
            "score_histogram": self._histogram_comparison(ref * 100.0, curr * 100.0, num_bins=10),
        }
