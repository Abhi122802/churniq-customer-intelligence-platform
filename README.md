# ChurnIQ — Customer Churn Prediction & Retention Intelligence Platform

An end-to-end data science, machine learning, explainable AI, and full-stack business intelligence application built on the **IBM Telco Customer Churn Dataset** (7,043 subscribers). It predicts churn probability, explains customer-level churn drivers with **SHAP**, quantifies monthly revenue at risk in **INR (`₹`)**, segments subscribers with **K-Means**, monitors feature drift (**PSI / KS-test**), and tracks retention campaign outcomes.

---

## Key Capabilities

- **Data Engineering & SQL Analytics**: Validated IBM Telco ingestion, cleaning (`ml/data/telco_loader.py`), PostgreSQL relational DDL (`sql/schema.sql`), and CTE/window-function analytics queries (`sql/analytics.sql`).
- **5-Model ML Pipeline & MLflow Tracking**: Stratified 70/15/15 Train/Val/Test benchmark across **Logistic Regression**, **Decision Tree**, **Random Forest**, **XGBoost**, and **LightGBM** with ROC-AUC, PR-AUC, F1, Precision, Recall, Brier calibration curves, 95% bootstrap confidence intervals, and slice-based error analysis.
- **SHAP Explainability & Risk Scoring**: Aggregated global & customer-level SHAP explanations mapped back to business features (`Contract Type`, `Customer Tenure`, `Internet Service`, `Online Security`, `Tech Support`, `Payment Method`), paired with configurable risk tiers (`Low`: 0–30%, `Medium`: 31–70%, `High`: 71–100%).
- **FastAPI REST Backend + JWT RBAC**: Endpoints for Executive Overview KPIs, Customer 360, live single & batch predictions, append-only prediction history, retention campaign management, CSV export, and drift/model metrics.
- **8-Page React Dashboard (Light SaaS Theme + Deep Navy Sidebar)**:
  1. **Executive Overview** (`/overview`) — 6 KPI cards, 5 Recharts visualizations, and portfolio filters
  2. **Customer Analytics** (`/customer-analytics`) — K-Means segments, tenure cohorts, monthly charge bands, CLV estimates, and payment behavior
  3. **Churn Analysis** (`/churn-analysis`) — Churn rate by tenure, contract, pricing band, payment method, and service add-ons
  4. **ML Predictions** (`/ml-predictions`) — Interactive live predictor with SHAP waterfall bar charts and audit log
  5. **High-Risk Customers** (`/high-risk-customers`) — Search, filter, sort, Customer 360 links, campaign assignment, and CSV export
  6. **Retention Campaigns** (`/retention-campaigns`) — Create campaigns, assign customers, log responses, and compare `₹` revenue saved vs cost
  7. **Customer 360** (`/customer-360` / `/customers/:id`) — Individual profile, services matrix, billing summary, SHAP drivers, and re-scoring
  8. **Model Performance** (`/model-performance`) — 5-model benchmark table, confusion matrices, calibration curve, global SHAP, and PSI/KS drift diagnostics

---

## Repository Structure

```text
├── airflow/dags/               # Weekly ETL/training & daily batch scoring/drift DAGs
├── backend/
│   ├── app/
│   │   ├── api/endpoints/      # Auth, analytics, customers, predictions, campaigns
│   │   ├── core/               # Config, SQLAlchemy DB engine, JWT security, logging
│   │   ├── database/seed.py    # Seeds 7,043 Telco customers, predictions & campaigns
│   │   ├── models/domain.py    # Relational ORM models
│   │   ├── schemas/            # Pydantic v2 request/response contracts
│   │   └── services/           # Analytics, ML inference & campaign services
│   └── tests/                  # FastAPI API & auth integration tests
├── data/
│   ├── raw/                    # IBM Telco Customer Churn CSV
│   └── processed/              # Cleaned Telco CSV
├── docs/architecture.md        # System & ML architecture notes
├── frontend/                   # React 18 + TypeScript + Vite + Tailwind + Recharts UI
├── ml/
│   ├── data/                   # Telco loader & cleaning audit
│   ├── evaluation/             # Metrics, calibration, bootstrap CIs, slice eval
│   ├── explainability/         # SHAP global & local attribution
│   ├── features/               # Feature engineering & ColumnTransformer builders
│   ├── inference/              # Real-time & batch predictor service
│   ├── monitoring/             # PSI & Kolmogorov-Smirnov drift detector
│   ├── segmentation/           # K-Means customer segmentation
│   └── training/               # Multi-model training + MLflow pipeline
├── notebooks/                  # 01_eda, 02_cleaning, 03_feature_engineering, 04_model_training
├── sql/                        # schema.sql (PostgreSQL DDL) & analytics.sql (CTEs)
├── tests/                      # ML pipeline & unit tests
├── Dockerfile
└── docker-compose.yml
```

---

## Quick Start (Local Development)

### 1. Create Virtual Environment & Install Dependencies
```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/Scripts/python.exe -r backend/requirements.txt -r backend/requirements-dev.txt -r ml/requirements.txt
```

### 2. Run ML Training Pipeline & Seed Database
```bash
.venv/Scripts/python.exe -m ml.training.train_pipeline
PYTHONPATH=".;backend" .venv/Scripts/python.exe backend/app/database/seed.py
```

### 3. Start FastAPI Backend & React Frontend
```bash
# Terminal 1 (Backend on http://localhost:8000)
PYTHONPATH=".;backend" .venv/Scripts/python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 (Frontend on http://localhost:3000)
cd frontend && npm install && npm run dev
```

Demo login accounts available in the UI **Sign In** modal:
- **Admin**: `admin@churniq.ai` / `Admin@123`
- **Analyst**: `analyst@churniq.ai` / `Analyst@123`
- **Viewer**: `viewer@churniq.ai` / `Viewer@123`

### 4. Run Automated Tests
```bash
.venv/Scripts/python.exe -m pytest
cd frontend && npm run build
```

### 5. Docker Compose Stack (PostgreSQL + Backend + Frontend + MLflow + Airflow)
```bash
docker compose up --build
```
