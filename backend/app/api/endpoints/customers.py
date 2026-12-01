"""Customer listing, CSV export, and Customer 360 endpoints."""
import csv
import io
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.domain_schemas import Customer360Response, PaginatedCustomersResponse
from app.services import analytics_service

router = APIRouter()


@router.get("/customers", response_model=PaginatedCustomersResponse)
def list_customers(
    search: Optional[str] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    contract_type: Optional[str] = Query(default=None),
    segment_name: Optional[str] = Query(default=None),
    sort_by: str = Query(default="churn_probability"),
    sort_order: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return analytics_service.list_customers(
        db=db,
        search=search,
        risk_category=risk_category,
        contract_type=contract_type,
        segment_name=segment_name,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get("/customers/export")
def export_customers_csv(
    search: Optional[str] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    contract_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    data = analytics_service.list_customers(
        db=db,
        search=search,
        risk_category=risk_category,
        contract_type=contract_type,
        sort_by="churn_probability",
        sort_order="desc",
        page=1,
        page_size=10000,
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "customer_id",
            "risk_category",
            "churn_probability",
            "monthly_charges_inr",
            "monthly_revenue_at_risk_inr",
            "tenure_months",
            "contract_type",
            "internet_service",
            "payment_method",
            "segment_name",
            "suggested_focus",
            "suggested_action",
        ]
    )
    for item in data["items"]:
        writer.writerow(
            [
                item["customer_id"],
                item["risk_category"],
                item["churn_probability"],
                item["monthly_charges"],
                item["monthly_revenue_at_risk"],
                item["tenure_months"],
                item["contract_type"],
                item["internet_service"],
                item["payment_method"],
                item["segment_name"],
                item["suggested_focus"],
                item["suggested_action"],
            ]
        )
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=churn_risk_customers.csv"},
    )


@router.get("/customers/{customer_id}", response_model=Customer360Response)
def customer_360(customer_id: str, db: Session = Depends(get_db)):
    data = analytics_service.get_customer_360(db=db, customer_id=customer_id)
    if data is None:
        raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found")
    return data
