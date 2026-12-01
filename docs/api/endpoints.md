# API Specifications

## Health Checks
- `GET /health`: Basic health check
- `GET /api/v1/health`: Detailed service health check and metadata

## Future Endpoints (Phases 5-6)
- `GET /api/v1/customers`: Paginated customer list with filters
- `GET /api/v1/customers/{id}`: Detailed customer profile, SHAP explanations, recommendations
- `POST /api/v1/predict/churn`: Real-time churn probability scoring
- `POST /api/v1/predict/clv`: Real-time CLV prediction
- `GET /api/v1/analytics/overview`: High-level executive KPI metrics
- `GET /api/v1/models/status`: Active MLflow model versions and performance
