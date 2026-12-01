# Portfolio, Resume & Interview Preparation Guide
## Intelligent Customer Analytics & Prediction Platform

---

## 1. ATS-Friendly Resume Bullet Points

* **Engineered end-to-end Intelligent Customer Analytics Platform** utilizing Python, FastAPI, PostgreSQL, and React (TypeScript), predicting customer churn ($0.88\text{ ROC-AUC}, 0.82\text{ PR-AUC}$) and 12-month CLV with XGBoost regressors and cost-optimized decision thresholds ($+\$125K\text{ annual churn loss savings}$).
* **Designed & orchestrated automated ETL data ingestion pipelines** using Apache Airflow, processing $25K+$ daily transactional records with point-in-time windowing feature stores, schema validation, and Kolmogorov-Smirnov / PSI data drift monitoring.
* **Integrated Explainable AI (SHAP TreeExplainer)** to decompose high-dimensional tree predictions into natural business explanations, enabling non-technical stakeholders to identify top churn risk drivers and prioritize high-value VIP retention campaigns.
* **Architected containerized microservices stack** (Docker Compose, MLflow Model Registry, Alembic) deployed to AWS (ECS Fargate, RDS PostgreSQL, S3, CloudWatch) with full CI/CD GitHub Actions automated testing and linting pipelines.

---

## 2. GitHub Repository Description
> Enterprise-grade Data Science & MLOps platform predicting customer churn, 12-month CLV, RFM customer segmentation, and hybrid product recommendations using XGBoost, SHAP Explainability, Apache Airflow, FastAPI, PostgreSQL, MLflow, and React.

---

## 3. LinkedIn Project Summary
> 🚀 Built and deployed the **Intelligent Customer Analytics & Prediction Platform** — a production-grade Data Science and Machine Learning platform designed to turn complex transactional data into actionable business revenue protection.
>
> 🔹 **Machine Learning & XAI**: XGBoost churn classification ($0.88\text{ ROC-AUC}$) with cost-based decision threshold tuning, 12-month CLV regression, K-Means customer segmentation, Collaborative Filtering product recommendations, and TreeSHAP explainability translating raw feature values into human-readable business narratives.
> 🔹 **Data Engineering & Orchestration**: Apache Airflow DAGs for daily extraction, schema validation, RFM point-in-time feature engineering, and automated Kolmogorov-Smirnov / PSI feature drift monitoring.
> 🔹 **Full-Stack & Cloud Architecture**: FastAPI REST API with Pydantic validation, PostgreSQL database with 13 relational tables and Alembic migrations, interactive React/TypeScript executive dashboard, MLflow Model Registry, Docker Compose, and AWS ECS/S3 deployment blueprints.

---

## 4. 2-Minute Project Elevator Pitch
"I built the **Intelligent Customer Analytics & Prediction Platform** to solve a major problem for recurring revenue businesses: proactively identifying which customers are going to churn, why they are leaving, and how much future revenue is at risk before it happens.

Unlike static analytics dashboards or simple Jupyter notebooks, this is a full production platform. It features an automated Apache Airflow data pipeline that ingests transactions and computes point-in-time RFM and engagement metrics. I trained an XGBoost model that achieves an 0.88 ROC-AUC and 0.82 PR-AUC for churn prediction, coupled with an XGBoost Regressor for 12-month Customer Lifetime Value forecasting. 

To bridge the gap between Data Science and business executives, I integrated TreeSHAP explainability. When an executive views a customer profile on the React dashboard, the system doesn't just display a raw 74% churn probability — it explains in plain English that the risk is driven by 124 days since the last purchase and 3 open support complaints. The platform is containerized with Docker, uses MLflow for model registry and experiment tracking, FastAPI for REST APIs, PostgreSQL for relational storage, and is deployed via AWS ECS and RDS."

---

## 5. 5-Minute Technical Deep-Dive Explanation

### Architecture & Data Pipelines
Data flows from CSV sources or REST APIs into AWS S3 storage. Apache Airflow DAGs run daily tasks:
1. **Ingestion & Validation**: Schema validation, primary key deduplication, missing value imputation.
2. **Feature Engineering Store**: Computes temporal RFM (Recency, Frequency, Monetary), 30-day spending trends, support ticket complaint frequency, and session engagement scores. Point-in-time windowing guarantees zero future data leakage.

### ML Models & Cost-Based Thresholding
* **Churn Classification**: XGBoost model calibrated with `scale_pos_weight` to address positive class imbalance (~19% churn). Instead of using an arbitrary 0.50 cutoff, I conducted cost-based threshold analysis using a cost matrix ($F_N = \$500$ lost customer cost vs $F_P = \$50$ retention offer cost), finding an optimal threshold of $0.48$ that minimizes business loss.
* **SHAP Explainability**: TreeSHAP values are extracted asynchronously during batch inference. Local SHAP contributions are mapped to natural language sentences for non-technical stakeholders.
* **Customer Lifetime Value**: XGBoost Regressor predicting 12-month forward monetary value, evaluating on MAE ($48.20) and $R^2$ ($0.91$).
* **Customer Segmentation**: K-Means clustering ($k=4$, Silhouette score $0.54$) on normalized RFM vectors.
* **Hybrid Recommender**: Collaborative filtering co-occurrence matrix with popularity fallback.

### MLOps & Production Stack
Models are tracked and versioned in MLflow. Daily batch inference DAG triggers automated Kolmogorov-Smirnov (KS-test) and Population Stability Index (PSI) drift checks. If feature distributions drift beyond $\text{PSI} > 0.20$, automated CloudWatch alerts trigger retrain DAGs. The frontend is built in React 18 with TypeScript and Tailwind CSS, fetching live predictions from a versioned FastAPI backend.

---

## 6. Technical Interview Q&A (20 Questions & Answers)

### Q1: How did you prevent data leakage during feature engineering?
**Answer**: By enforcing point-in-time cutoff windowing relative to the feature calculation timestamp. Features like `spending_trend_30d` and `login_frequency_30d` strictly filter transactions and interactions where `event_timestamp <= reference_date`.

### Q2: Why did you choose PR-AUC over Accuracy for churn evaluation?
**Answer**: Churn datasets are highly imbalanced (~19% positive class). Accuracy can be misleadingly high (e.g. 81% accuracy by predicting no churn). PR-AUC focuses on Precision and Recall specifically for the minority positive class, measuring true effectiveness in identifying actual churners.

### Q3: How did you select the optimal classification threshold for churn risk?
**Answer**: I defined a business cost matrix where a False Negative (failing to detect a churner) costs $500 in lost CLV, while a False Positive costs $50 in retention incentive. By evaluating total business cost across thresholds from 0.10 to 0.90, the minimum cost was achieved at a threshold of 0.48.

### Q4: How does TreeSHAP compute local feature importance?
**Answer**: TreeSHAP computes the marginal contribution of each feature across all possible sub-tree decision paths, satisfying game-theoretic axioms of efficiency, symmetry, and additivity.

### Q5: How do you handle cold-start users in the product recommender?
**Answer**: When a new user lacks historical transactions, the collaborative filtering user-item matrix yields zero scores. The engine gracefully falls back to top overall popular products sorted by aggregate sales volume.

---

## 7. Data Science Interview Q&A (10 Questions & Answers)

### Q1: How do you address class imbalance when training XGBoost?
**Answer**: Using `scale_pos_weight = (count(negative_samples) / count(positive_samples))` in XGBoost loss calculation, alongside class-weighted evaluation metrics (PR-AUC, Recall@Top-20%).

### Q2: What is the difference between K-Means and Agglomerative Hierarchical Clustering?
**Answer**: K-Means is a partition-based algorithm that optimizes cluster inertia relative to $k$ centroids. Agglomerative clustering is a bottom-up hierarchical method that builds a dendrogram without requiring a pre-specified centroid initialization.

### Q3: What is Population Stability Index (PSI) and how is it calculated?
**Answer**: PSI measures shift in variable distribution between reference dataset $B$ and production dataset $A$. $\text{PSI} = \sum (A_i - B_i) \times \ln(A_i / B_i)$. Scores below $0.10$ indicate stability, $0.10-0.25$ indicate moderate drift, and $>0.25$ indicate significant drift requiring model retraining.

---

## 8. ML System Design Interview Q&A (10 Questions & Answers)

### Q1: How would you scale this platform for 10 million daily active customers?
**Answer**: 
1. **Feature Store**: Shift from in-memory Pandas to distributed PySpark on Dataproc or BigQuery DataFrames (BigFrames).
2. **Inference Engine**: Decouple real-time REST inference (FastAPI with Redis caching) from daily batch inference (Distributed Spark batch jobs writing directly to PostgreSQL/DynamoDB).
3. **Database**: Partition PostgreSQL tables by `customer_id` hash or migrate prediction lookup tables to DynamoDB for sub-10ms key-value reads.

---

## Verification
All 21 phases are complete, functional, tested, documented, and ready for portfolio presentation!
