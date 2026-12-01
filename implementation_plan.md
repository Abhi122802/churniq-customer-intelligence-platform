# PHASE 1: Architecture and Technical Design
## Intelligent Customer Analytics & Prediction Platform

---

### Executive Summary

The **Intelligent Customer Analytics & Prediction Platform** is an enterprise-grade, end-to-end Machine Learning and Data Engineering application. It combines robust data pipeline orchestration (Apache Airflow), relational data modeling (PostgreSQL + Alembic), scalable machine learning & explainability (Scikit-Learn, XGBoost, SHAP, MLflow), a high-performance REST backend (FastAPI), an interactive frontend executive dashboard (React, TypeScript, Vite, Tailwind CSS, Recharts), and cloud infrastructure (AWS ECS, RDS, S3, ECR, CloudWatch).

---

## 1. Business Requirements & Problem Mapping

The platform addresses 12 core business questions:

| # | Business Question | Module / ML Solution | Core Tech & Strategy |
|---|-------------------|----------------------|----------------------|
| **1** | Which customers are likely to churn? | Churn Model (Binary Classification) | XGBoost / Random Forest classifier producing binary risk flags |
| **2** | What is each customer's churn probability? | Churn Model | Calibrated probability outputs ($P(\text{churn}) \in [0, 1]$) |
| **3** | Why is a customer likely to churn? | Explainable AI (SHAP) | Individual SHAP waterfall values translated into natural business explanations |
| **4** | Which customers are at the highest risk? | Churn Analytics & Risk Categorization | Cost-optimized probability thresholds: Low ($<0.30$), Medium ($0.30-0.65$), High ($>0.65$) |
| **5** | Which customers have highest predicted CLV? | CLV Prediction Model | Regression model predicting 12-month expected monetary value |
| **6** | Which customer segments exist? | Customer Segmentation | Unsupervised Clustering (K-Means / Agglomerative) using RFM + engagement vectors |
| **7** | What products should be recommended? | Recommendation System | Hybrid Collaborative + Content-based recommendation filtering |
| **8** | Which high-value customers are at risk? | Risk-Value Matrix Analytics | Multi-dimensional query intersecting High CLV ($\text{Top 20\%}$) & High Churn Risk |
| **9** | Main factors driving global churn? | Global SHAP Feature Importance | SHAP summary plots & feature magnitude analysis aggregated across dataset |
| **10** | How is customer behavior changing over time? | Cohort & Behavioral Trend Analysis | Dynamic SQL CTEs / Window Functions tracking tenure, spending velocity, login frequency |
| **11** | Is the ML model performing reliably? | MLflow Model Performance Monitoring | ROC-AUC, PR-AUC, F1, RMSE tracking against production baseline metrics |
| **12** | Has production data drifted from training data? | Data & Prediction Drift Engine | Evidently AI / Statistical Tests (KS-test, PSI) running on daily batch inference |

---

## 2. Technical Risks & Mitigation Strategies

```
+------------------------------------+---------------------------------------------------+---------------------------------------------------+
| Risk Area                          | Risk Description                                  | Mitigation Strategy                               |
+------------------------------------+---------------------------------------------------+---------------------------------------------------+
| Class Imbalance in Churn           | Real-world churn data is heavily skewed (~15-20% | SMOTE/ADASYN oversampling, class weighting, and   |
|                                    | positive class), leading to biased predictions.   | evaluation via PR-AUC & Cost-Based Thresholding.  |
+------------------------------------+---------------------------------------------------+---------------------------------------------------+
| Data Leakage in Feature Store      | Future transaction data leaking into past feature | Strict point-in-time joins for training data,    |
|                                    | definitions during ML dataset creation.           | rolling temporal windows, modular pipelines.      |
+------------------------------------+---------------------------------------------------+---------------------------------------------------+
| SHAP Computational Overhead        | Computing exact TreeSHAP for large customer base | Precompute SHAP values asynchronously during      |
|                                    | can cause high latency during API requests.       | batch inference DAG; store insights in PostgreSQL.|
+------------------------------------+---------------------------------------------------+---------------------------------------------------+
| Cold-Start in Recommendation Engine| New users/products lack transaction history for   | Fallback to popularity-based / demographic content|
|                                    | collaborative filtering.                          | recommendation filtering for cold-start cases.    |
+------------------------------------+---------------------------------------------------+---------------------------------------------------+
| Container Resource Limits          | Running Airflow, MLflow, Postgres, FastAPI, and   | Optimized Docker Compose resource allocations,    |
|                                    | React locally may exceed memory constraints.      | lightweight base images (python:3.11-slim).       |
+------------------------------------+---------------------------------------------------+---------------------------------------------------+
```

---

## 3. High-Level System Architecture

```
                  +-------------------------------------------------------------+
                  |                         DATA SOURCES                        |
                  |             (CSV Ingestion / REST APIs / Synthetic)         |
                  +------------------------------+------------------------------+
                                                 |
                                                 v
                  +-------------------------------------------------------------+
                  |                      AWS S3 STORAGE                         |
                  |                (s3://platform-bucket/raw/)                  |
                  +------------------------------+------------------------------+
                                                 |
                                                 v
                  +-------------------------------------------------------------+
                  |                  APACHE AIRFLOW ETL PIPELINE                |
                  |  [Ingestion] -> [Validation] -> [Cleaning] -> [Features]   |
                  +------------------------------+------------------------------+
                                                 |
                                                 v
                  +-------------------------------------------------------------+
                  |                     POSTGRESQL DATABASE                     |
                  |  (Dimensional Tables, Features, Predictions, Audit Logs)    |
                  +-----------------------+----------------------+--------------+
                                          |                      |
                                          v                      v
                  +-----------------------+------+   +-----------+--------------+
                  |      ANALYTICS ENGINE        |   |    ML PIPELINE & MLFLOW  |
                  |  (SQL CTEs, Aggregations,    |   |  (Churn, CLV, Segment,    |
                  |   Cohort & Trend Analysis)   |   |   Recommender, SHAP)     |
                  +-----------------------+------+   +-----------+--------------+
                                          |                      |
                                          +----------+-----------+
                                                     |
                                                     v
                  +-------------------------------------------------------------+
                  |                     FASTAPI REST BACKEND                    |
                  |        (/api/v1/customers, /predict, /analytics, /models)   |
                  +------------------------------+------------------------------+
                                                 |
                                                 v
                  +-------------------------------------------------------------+
                  |                     REACT FRONTEND DASHBOARD                |
                  |  (Executive, Churn Risk, Detail, Segments, Monitoring Pages)  |
                  +-------------------------------------------------------------+
```

---

## 4. PostgreSQL Relational Database Schema

```mermaid
erDiagram
    CUSTOMERS ||--o{ TRANSACTIONS : "places"
    CUSTOMERS ||--o{ SUPPORT_TICKETS : "submits"
    CUSTOMERS ||--o{ CUSTOMER_INTERACTIONS : "logs"
    CUSTOMERS ||--|| CUSTOMER_FEATURES : "has"
    CUSTOMERS ||--o{ CHURN_PREDICTIONS : "receives"
    CUSTOMERS ||--o{ CLV_PREDICTIONS : "receives"
    CUSTOMERS ||--o{ CUSTOMER_SEGMENTS : "assigned"
    CUSTOMERS ||--o{ RECOMMENDATIONS : "given"
    PRODUCTS ||--o{ TRANSACTIONS : "contains"
    PRODUCTS ||--o{ RECOMMENDATIONS : "recommended"
    MODEL_VERSIONS ||--o{ MODEL_METRICS : "evaluates"

    CUSTOMERS {
        uuid customer_id PK
        string first_name
        string last_name
        string email
        int age
        string gender
        string location
        date signup_date
        string subscription_type
        string payment_method
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    PRODUCTS {
        uuid product_id PK
        string sku
        string product_name
        string category
        decimal price
        boolean in_stock
        timestamp created_at
    }

    TRANSACTIONS {
        uuid transaction_id PK
        uuid customer_id FK
        uuid product_id FK
        timestamp transaction_date
        int quantity
        decimal unit_price
        decimal total_amount
        string payment_status
    }

    SUPPORT_TICKETS {
        uuid ticket_id PK
        uuid customer_id FK
        string category
        string priority
        string status
        int resolution_time_hours
        boolean complaint_raised
        timestamp created_at
    }

    CUSTOMER_INTERACTIONS {
        uuid interaction_id PK
        uuid customer_id FK
        string channel
        timestamp interaction_date
        int session_duration_seconds
        int pages_visited
    }

    CUSTOMER_FEATURES {
        uuid feature_id PK
        uuid customer_id FK
        date feature_date
        int tenure_months
        decimal rfm_recency_days
        int rfm_frequency
        decimal rfm_monetary
        decimal avg_order_value
        decimal spending_trend_30d
        int support_tickets_30d
        int complaints_count
        int login_frequency_30d
        decimal engagement_score
        timestamp generated_at
    }

    CHURN_PREDICTIONS {
        uuid prediction_id PK
        uuid customer_id FK
        string model_version
        decimal churn_probability
        string risk_level
        jsonb top_shap_reasons
        timestamp prediction_date
    }

    CLV_PREDICTIONS {
        uuid clv_id PK
        uuid customer_id FK
        string model_version
        decimal predicted_clv_12m
        string clv_tier
        timestamp prediction_date
    }

    CUSTOMER_SEGMENTS {
        uuid segment_id PK
        uuid customer_id FK
        int cluster_id
        string segment_name
        jsonb segment_features
        timestamp assigned_at
    }

    RECOMMENDATIONS {
        uuid recommendation_id PK
        uuid customer_id FK
        uuid product_id FK
        decimal recommendation_score
        int rank
        timestamp generated_at
    }

    MODEL_VERSIONS {
        uuid model_id PK
        string model_name
        string version
        string stage
        string artifact_path
        timestamp trained_at
    }

    MODEL_METRICS {
        uuid metric_id PK
        uuid model_id FK
        string metric_name
        decimal metric_value
        timestamp recorded_at
    }

    DATA_QUALITY_LOGS {
        uuid log_id PK
        string dag_id
        string check_type
        string status
        int records_passed
        int records_failed
        jsonb error_details
        timestamp executed_at
    }
```

---

## 5. Machine Learning Pipeline Architecture

### 5.1 Model Breakdown & Metrics Matrix

```
+------------------+-----------------------------+------------------------------------+---------------------------------------+
| Model            | Algorithm Candidates        | Evaluation Metrics                 | Business Target                       |
+------------------+-----------------------------+------------------------------------+---------------------------------------+
| Churn Prediction | Logistic Regression (Base), | PR-AUC (Primary), ROC-AUC,         | Identify high-risk customers early    |
|                  | Random Forest, XGBoost      | Recall@Top-20%, Precision, F1     | to apply targeted retention campaigns.|
+------------------+-----------------------------+------------------------------------+---------------------------------------+
| CLV Prediction   | Linear Regression (Base),   | MAE (Primary), RMSE,               | Segment revenue potential to focus    |
|                  | Ridge, XGBoost Regressor    | R-squared ($R^2$)                  | VIP support and retention effort.     |
+------------------+-----------------------------+------------------------------------+---------------------------------------+
| Customer         | K-Means Clustering,         | Silhouette Score (Primary),        | Group customers by behavioral patterns|
| Segmentation     | Agglomerative Clustering    | Davies-Bouldin Index               | for personalized marketing strategies.|
+------------------+-----------------------------+------------------------------------+---------------------------------------+
| Product          | Collaborative Filtering     | Precision@K, Recall@K,             | Increase average order value through  |
| Recommender      | (Matrix Fact.) + Content-Based| MAP@K                              | targeted product recommendations.     |
+------------------+-----------------------------+------------------------------------+---------------------------------------+
```

### 5.2 SHAP Explainability Engine
* **Global Explanations**: Aggregated TreeSHAP feature importance calculated across test cohorts, rendering SHAP summary plots & mean $|\text{SHAP}|$ values.
* **Local Explanations**: For any customer ID, translate the individual SHAP values into plain business English:
  * Positive SHAP contributors: *"High churn risk driven by 125 days since last purchase (+0.32 probability) and 4 support complaints (+0.18 probability)"*.
  * Negative SHAP contributors: *"Churn risk reduced by 24-month tenure (-0.15 probability)"*.

### 5.3 MLflow Lifecycle & Promotion Workflow
* **Experiment Tracking**: Log dataset hashes, hyperparameters (learning rate, tree depth, estimators), run metrics, and confusion matrices.
* **Model Registry Stages**:
  $$\text{Development} \xrightarrow[\text{Automated Gate Check}]{\text{Validation Tests Pass}} \text{Staging} \xrightarrow[\text{Performance Baseline Exceeded}]{\text{Manual / Automated Promotion}} \text{Production}$$

---

## 6. Apache Airflow Pipeline Architecture

Airflow orchestrates 6 decoupled DAG workflows:

```
+-----------------------------------------------------------------------------------+
| AIRFLOW DAG ORCHESTRATION                                                         |
|                                                                                   |
| 1. dag_data_ingestion:      S3 Raw Ingestion -> File Schema Audit -> Staging DB   |
| 2. dag_data_quality:        Missing Checks -> Range Validation -> Anomaly Audit   |
| 3. dag_feature_store:       RFM Engine -> Temporal Trends -> Feature DB Load    |
| 4. dag_ml_training:         MLflow Retrain -> Metric Validation -> Registry Prom |
| 5. dag_batch_inference:     Production Model -> Churn/CLV Predictions -> Postgres |
| 6. dag_model_monitoring:    Drift Engine -> KS / PSI Tests -> CloudWatch Alerts  |
+-----------------------------------------------------------------------------------+
```

---

## 7. AWS Deployment Architecture & Cost Optimization

### Architecture Overview (Cost-Effective Portfolio Setup)

```
                            +--------------------------+
                            |     AWS Route 53 / CloudFront |
                            +------------+-------------+
                                         |
                                         v
                            +--------------------------+
                            |   AWS Application LB     |
                            +------------+-------------+
                                         |
                       +-----------------+-----------------+
                       |                                   |
                       v                                   v
        +------------------------------+   +------------------------------+
        |   AWS ECS Fargate: Frontend  |   |   AWS ECS Fargate: Backend   |
        |   (React Container via Nginx)|   |   (FastAPI REST Container)   |
        +------------------------------+   +---------------+--------------+
                                                           |
                                                           v
        +------------------------------+   +------------------------------+
        |  AWS ECS Fargate: Pipelines  |   |    AWS RDS PostgreSQL        |
        |  (Airflow & MLflow Services) |   |    (Multi-AZ db.t4g.micro)   |
        +--------------+---------------+   +------------------------------+
                       |
                       v
        +------------------------------+
        |        AWS S3 Bucket         |
        |   (Raw CSVs & ML Artifacts)  |
        +------------------------------+
```

### AWS Cost Control Strategy
1. **Compute**: AWS ECS Fargate using Spot instances (saves up to 70% cost) or a single modest EC2 instance (`t3.medium`) running Docker Compose for portfolio demonstration.
2. **Database**: AWS RDS PostgreSQL (`db.t4g.micro` - Free Tier eligible).
3. **Artifact Storage**: AWS S3 Standard with lifecycle policy to archive raw datasets after 30 days.

---

## 8. Proposed Repository Structure

```
intelligent-customer-analytics/
├── .github/
│   └── workflows/
│       ├── ci.yml                   # Lint, test, build validation
│       └── cd.yml                   # AWS ECR/ECS deployment pipeline
├── airflow/
│   ├── dags/
│   │   ├── dag_01_ingestion.py
│   │   ├── dag_02_data_quality.py
│   │   ├── dag_03_features.py
│   │   ├── dag_04_training.py
│   │   ├── dag_05_inference.py
│   │   └── dag_06_monitoring.py
│   └── plugins/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── endpoints/
│   │   │       │   ├── analytics.py
│   │   │       │   ├── customers.py
│   │   │       │   ├── models.py
│   │   │       │   └── predict.py
│   │   │       └── router.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   └── logging.py
│   │   ├── models/                  # SQLAlchemy ORM models
│   │   ├── repositories/            # Data access layer
│   │   ├── schemas/                 # Pydantic data schemas
│   │   ├── services/                # Business logic & ML inference wrappers
│   │   └── main.py                  # FastAPI application entrypoint
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── database/
│   ├── migrations/                  # Alembic migrations directory
│   │   ├── versions/
│   │   └── env.py
│   ├── sql/                         # Custom analytical SQL queries & views
│   └── alembic.ini
├── frontend/
│   ├── src/
│   │   ├── components/              # Shared UI cards, tables, charts, alerts
│   │   ├── hooks/                   # React custom data fetching hooks
│   │   ├── pages/                   # 8 main dashboard views
│   │   ├── services/                # Axios API client modules
│   │   ├── types/                   # TypeScript interfaces
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── infrastructure/
│   ├── aws/                         # CloudFormation / Terraform scripts
│   └── docker/                      # Specialized Docker configs
├── ml/
│   ├── data/                        # Sample & raw dataset management
│   ├── explainability/             # SHAP local & global explainer wrappers
│   ├── features/                    # Feature engineering transformers
│   ├── inference/                  # Production inference wrappers
│   ├── models/                      # ML algorithms (Churn, CLV, Seg, Rec)
│   ├── monitoring/                 # Drift and data quality analyzers
│   └── training/                    # Model training & MLflow logging scripts
├── notebooks/
│   ├── 01_eda.ipynb                 # Reusable EDA pipeline & visualizations
│   ├── 02_feature_engineering.ipynb
│   └── 03_model_experiments.ipynb
├── tests/
│   ├── integration/
│   └── unit/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── LICENSE
└── README.md
```

---

## 9. MVP Scope vs. Future Enhancements

### MVP Scope (Current Build Phase)
* Synthetic/Public realistic Telco/E-commerce customer analytics dataset (~10,000 records).
* Full PostgreSQL relational schema with Alembic migrations.
* Scikit-Learn / XGBoost Churn & CLV models with SHAP local explanations.
* RFM & Behavioral K-Means Customer Segmentation.
* Matrix Factorization Recommender.
* Comprehensive FastAPI backend with 14+ REST endpoints.
* Interactive 8-page React Executive Dashboard with Recharts visualizer.
* Complete Docker Compose setup & Pytest suite.

### Future Enhancements
* Real-time streaming ingestion via Apache Kafka / AWS Kinesis.
* Automated hyperparameter tuning with Optuna.
* Multi-tenant authorization and RBAC security in FastAPI.
* Advanced Deep Learning recommendation models (Neural Collaborative Filtering).

---

## 10. Detailed 21-Phase Development Roadmap

```
Phase 1: Architecture & Technical Design (COMPLETED / UNDER REVIEW)
Phase 2: Repository & Project Structure Setup
Phase 3: PostgreSQL Database & Alembic Migrations
Phase 4: Data Ingestion & Synthetic Dataset Pipeline
Phase 5: Apache Airflow ETL Pipeline
Phase 6: Exploratory Data Analysis (EDA Pipeline & Notebooks)
Phase 7: Modular Feature Engineering Store
Phase 8: Machine Learning Model 1 — Churn Prediction Pipeline
Phase 9: Explainable AI — SHAP Integration Engine
Phase 10: Machine Learning Model 2 — Customer Lifetime Value (CLV)
Phase 11: Machine Learning Model 3 — Unsupervised Customer Segmentation
Phase 12: Machine Learning Model 4 — Hybrid Product Recommendation System
Phase 13: MLflow Experiment Tracking & Model Registry Promotion
Phase 14: FastAPI Production REST Backend
Phase 15: React Executive Dashboard & Visualization System
Phase 16: Docker & Docker Compose Containerization
Phase 17: End-to-End Automated Testing (Pytest & TestClient)
Phase 18: Data Quality & Data Drift Monitoring System
Phase 19: CI/CD Pipeline Configuration (GitHub Actions)
Phase 20: AWS Cloud Deployment Architecture & Blueprints
Phase 21: Final Documentation, Resume Bullet Points & Interview Prep
```

---

## Verification & Review Instructions

> [!IMPORTANT]
> This Implementation Plan outlines Phase 1 (Technical Architecture and Engineering Design). Upon user review and approval, development will immediately move into **Phase 2: Repository & Project Structure Setup**.
