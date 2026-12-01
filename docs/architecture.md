# ChurnIQ — System Architecture (Customer Churn Prediction & Retention Intelligence Platform)

## 1. End-to-End Flow

```
IBM Telco Dataset (data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv, 7,043 rows)
        │
        ▼
Data Engineering & Feature Pipeline (ml/data/telco_loader.py, ml/features/telco_features.py)
  - Schema validation, customerID deduplication, TotalCharges imputation with missingness flag
  - Leak-free ColumnTransformer (StandardScaler + OrdinalEncoder + OneHotEncoder) fitted on train only
        │
        ▼
ML Experimentation, SHAP & Segmentation (ml/training/train_pipeline.py, ml/explainability/shap_explainer.py)
  - Stratified 70% Train / 15% Validation / 15% Test splits
  - 5 Models: Logistic Regression, Decision Tree, Random Forest, XGBoost, LightGBM
  - MLflow tracking + Calibration curves + 95% Bootstrap CIs + K-Means segmentation + PSI/KS drift
        │
        ▼
Relational Database (sql/schema.sql — PostgreSQL in Docker / SQLite local dev)
  - customers, subscriptions, customer_services, billing_records, support_tickets
  - churn_predictions (append-only history), retention_campaigns, campaign_customers, campaign_outcomes, model_versions, users
        │
        ▼
FastAPI REST Backend (backend/app/main.py)
  - /api/auth/* (JWT + RBAC), /api/dashboard/overview, /api/customers, /api/customers/{id}
  - /api/predict, /api/predict/batch, /api/predictions, /api/analytics/churn, /api/analytics/segments
  - /api/campaigns*, /api/model/metrics
        │
        ▼
React + TypeScript + Recharts Dashboard (frontend/src/)
  - 8 Interactive Modules: Executive Overview, Customer Analytics, Churn Analysis,
    ML Predictions, High-Risk Customers, Retention Campaigns, Customer 360, Model Performance
```

## 2. Leak-Free ML & Explainability Design

1. **Zero Data Leakage**: Stratified splitting (`4,930` train / `1,056` validation / `1,057` test) happens prior to fitting `ColumnTransformer` scalers and encoders. Cost-optimal probability thresholds are tuned exclusively on the validation fold.
2. **Truthful Feature Engineering**: All engineered features (`service_count`, `avg_monthly_spend`, `charge_delta`, `has_security_support`, `is_auto_pay`, `is_month_to_month`, `tenure_band`, `monthly_charge_band`) are derived strictly from existing IBM Telco columns without fabricating unavailable temporal logs.
3. **Business-Readable SHAP**: Transformed one-hot SHAP attributions are summed back to their original business feature names so analysts see clear drivers (e.g., `Contract Type`, `Customer Tenure`, `Internet Service`, `Online Security`) and recommended retention actions.

## 3. Append-Only Prediction Audit & Campaign Tracking

Every prediction call to `POST /api/predict` or `POST /api/predict/batch` for a stored customer inserts a new timestamped row into `churn_predictions` rather than overwriting previous scores, enabling full historical risk tracking in Customer 360. Retention campaigns track assignments, customer responses, intervention spend (`₹`), and measured revenue saved (`₹`).
