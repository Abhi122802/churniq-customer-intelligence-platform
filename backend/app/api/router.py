from fastapi import APIRouter

from app.api.endpoints import analytics, auth, campaigns, customers, predictions
from app.api.routes import health

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(analytics.router, tags=["Analytics"])
api_router.include_router(customers.router, tags=["Customers"])
api_router.include_router(predictions.router, tags=["Predictions & Models"])
api_router.include_router(campaigns.router, tags=["Retention Campaigns"])
