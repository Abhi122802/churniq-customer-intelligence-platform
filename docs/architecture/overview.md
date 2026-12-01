# System Architecture Overview

The **Intelligent Customer Analytics & Prediction Platform** is composed of:
1. **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts.
2. **Backend**: FastAPI, Pydantic v2, SQLAlchemy 2.0, Uvicorn.
3. **Database**: PostgreSQL 15 with Alembic schema versioning.
4. **Data Pipelines**: Apache Airflow 2.8+ ETL, validation, and batch scoring DAGs.
5. **Machine Learning**: XGBoost, Scikit-Learn, SHAP, and MLflow model registry.
6. **Infrastructure**: Docker Compose for local development; AWS ECS, RDS, S3 for cloud deployment.
