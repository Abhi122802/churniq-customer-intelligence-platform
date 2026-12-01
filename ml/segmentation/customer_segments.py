"""Customer segmentation using K-Means on Telco tenure, charges, and service adoption."""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from ml.features.telco_features import engineer_telco_features

SEGMENT_FEATURE_COLS = ["tenure", "MonthlyCharges", "TotalCharges", "service_count"]


class TelcoCustomerSegmentation:
    """K-Means segmentation with automatic silhouette-guided k selection and PCA 2D projection."""

    def __init__(self, k_range: Tuple[int, int] = (3, 6), random_state: int = 42) -> None:
        self.k_range = k_range
        self.random_state = random_state
        self.scaler = StandardScaler()
        self.kmeans: KMeans | None = None
        self.pca = PCA(n_components=2, random_state=random_state)
        self.cluster_names: Dict[int, str] = {}
        self.silhouette_scores: Dict[int, float] = {}

    def fit_transform(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        featured = engineer_telco_features(df)
        X = featured[SEGMENT_FEATURE_COLS].astype(float).values
        X_scaled = self.scaler.fit_transform(X)

        best_k = 4
        best_sil = -1.0
        scores: Dict[int, float] = {}
        for k in range(self.k_range[0], self.k_range[1] + 1):
            km = KMeans(n_clusters=k, n_init=10, random_state=self.random_state)
            labels = km.fit_predict(X_scaled)
            sil = float(silhouette_score(X_scaled, labels))
            scores[k] = round(sil, 4)
            if sil > best_sil:
                best_sil = sil
                best_k = k

        self.silhouette_scores = scores
        self.kmeans = KMeans(n_clusters=best_k, n_init=10, random_state=self.random_state)
        cluster_ids = self.kmeans.fit_predict(X_scaled)
        pca_coords = self.pca.fit_transform(X_scaled)

        featured["cluster_id"] = cluster_ids
        featured["pca_x"] = np.round(pca_coords[:, 0], 4)
        featured["pca_y"] = np.round(pca_coords[:, 1], 4)

        self.cluster_names = self._assign_business_names(featured)
        featured["segment_name"] = featured["cluster_id"].map(self.cluster_names)

        summary = self._build_segment_summary(featured, best_k, best_sil)
        return featured, summary

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.kmeans is None:
            raise RuntimeError("Segmentation model must be fitted before calling predict().")
        featured = engineer_telco_features(df)
        X_scaled = self.scaler.transform(featured[SEGMENT_FEATURE_COLS].astype(float).values)
        cluster_ids = self.kmeans.predict(X_scaled)
        pca_coords = self.pca.transform(X_scaled)
        featured["cluster_id"] = cluster_ids
        featured["segment_name"] = featured["cluster_id"].map(self.cluster_names)
        featured["pca_x"] = np.round(pca_coords[:, 0], 4)
        featured["pca_y"] = np.round(pca_coords[:, 1], 4)
        return featured

    def _assign_business_names(self, df_clustered: pd.DataFrame) -> Dict[int, str]:
        """Assign human-readable labels based on cluster tenure & monthly spend centroids."""
        stats = (
            df_clustered.groupby("cluster_id")[["tenure", "MonthlyCharges", "service_count", "churn"]]
            .mean()
            .reset_index()
        )
        # Rank clusters by composite lifecycle & spend profile
        names: Dict[int, str] = {}
        used_names = set()
        for _, row in stats.sort_values(["tenure", "MonthlyCharges"], ascending=[False, False]).iterrows():
            cid = int(row["cluster_id"])
            tenure = float(row["tenure"])
            charges = float(row["MonthlyCharges"])
            churn = float(row["churn"]) if "churn" in row else 0.0

            if tenure >= 42 and charges >= 65 and "Loyal Champions" not in used_names:
                label = "Loyal Champions"
            elif churn >= 0.35 and charges >= 65 and "High-Value At-Risk" not in used_names:
                label = "High-Value At-Risk"
            elif tenure <= 18 and charges < 50 and "Budget Newcomers" not in used_names:
                label = "Budget Newcomers"
            elif tenure <= 24 and "Early-Tenure Growth" not in used_names:
                label = "Early-Tenure Growth"
            elif "Core Subscribers" not in used_names:
                label = "Core Subscribers"
            else:
                label = f"Segment {cid + 1}"

            used_names.add(label)
            names[cid] = label
        return names

    def _build_segment_summary(self, df_clustered: pd.DataFrame, best_k: int, best_sil: float) -> Dict[str, Any]:
        profiles: List[Dict[str, Any]] = []
        for cid, grp in df_clustered.groupby("cluster_id"):
            monthly_rev = float(grp["MonthlyCharges"].sum())
            churn_rate = float(grp["churn"].mean()) if "churn" in grp.columns else 0.0
            profiles.append(
                {
                    "cluster_id": int(cid),
                    "segment_name": self.cluster_names[int(cid)],
                    "customer_count": int(len(grp)),
                    "share_pct": round(float(len(grp) / len(df_clustered) * 100), 1),
                    "avg_tenure_months": round(float(grp["tenure"].mean()), 1),
                    "avg_monthly_charges": round(float(grp["MonthlyCharges"].mean()), 2),
                    "avg_total_charges": round(float(grp["TotalCharges"].mean()), 2),
                    "avg_service_count": round(float(grp["service_count"].mean()), 2),
                    "churn_rate": round(churn_rate, 4),
                    "monthly_revenue": round(monthly_rev, 2),
                    "estimated_revenue_at_risk": round(
                        float(grp.loc[grp["churn"] == 1, "MonthlyCharges"].sum()) if "churn" in grp.columns else monthly_rev * churn_rate,
                        2,
                    ),
                }
            )
        profiles.sort(key=lambda x: x["customer_count"], reverse=True)
        return {
            "optimal_k": best_k,
            "best_silhouette_score": round(best_sil, 4),
            "silhouette_by_k": {str(k): v for k, v in self.silhouette_scores.items()},
            "segments": profiles,
        }
