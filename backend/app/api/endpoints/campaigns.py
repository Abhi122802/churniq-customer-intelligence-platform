"""Retention campaign management, customer assignment, and outcome tracking endpoints."""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_optional, require_roles
from app.models.domain import (
    CampaignCustomer,
    CampaignOutcome,
    Customer,
    RetentionCampaign,
    Subscription,
    User,
)
from app.schemas.domain_schemas import (
    CampaignAssignRequest,
    CampaignCreate,
    CampaignOutcomeCreate,
    CampaignUpdate,
)
from app.services import analytics_service

router = APIRouter()


@router.get("/campaigns")
def list_campaigns(db: Session = Depends(get_db)):
    return analytics_service.list_campaigns(db=db)


@router.get("/campaigns/analytics")
def campaigns_effectiveness_analytics(db: Session = Depends(get_db)):
    return analytics_service.get_campaign_effectiveness_analytics(db=db)


@router.post("/campaigns", status_code=201)
def create_campaign(
    payload: CampaignCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "analyst"])),
):
    campaign = RetentionCampaign(
        campaign_id=str(uuid.uuid4()),
        name=payload.name,
        description=payload.description,
        target_risk_tier=payload.target_risk_tier,
        offer_type=payload.offer_type,
        status=payload.status,
        budget_inr=payload.budget_inr,
        created_by=current_user.full_name,
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return {
        "campaign_id": campaign.campaign_id,
        "name": campaign.name,
        "status": campaign.status,
    }


@router.patch("/campaigns/{campaign_id}")
def update_campaign(
    campaign_id: str,
    payload: CampaignUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "analyst"])),
):
    campaign = db.query(RetentionCampaign).filter(RetentionCampaign.campaign_id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if payload.name is not None:
        campaign.name = payload.name
    if payload.description is not None:
        campaign.description = payload.description
    if payload.status is not None:
        campaign.status = payload.status
    if payload.offer_type is not None:
        campaign.offer_type = payload.offer_type
    if payload.budget_inr is not None:
        campaign.budget_inr = payload.budget_inr
    campaign.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

    db.commit()
    return {"campaign_id": campaign.campaign_id, "status": campaign.status, "name": campaign.name}


@router.post("/campaigns/{campaign_id}/assign", status_code=201)
def assign_customers_to_campaign(
    campaign_id: str,
    payload: CampaignAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "analyst"])),
):
    campaign = db.query(RetentionCampaign).filter(RetentionCampaign.campaign_id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    added = 0
    for cid in payload.customer_ids:
        cust = db.query(Customer).filter(Customer.customer_id == cid).first()
        if not cust:
            continue
        existing = (
            db.query(CampaignCustomer)
            .filter(CampaignCustomer.campaign_id == campaign_id, CampaignCustomer.customer_id == cid)
            .first()
        )
        if existing:
            existing.assigned_action = payload.assigned_action
            existing.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        else:
            db.add(
                CampaignCustomer(
                    assignment_id=str(uuid.uuid4()),
                    campaign_id=campaign_id,
                    customer_id=cid,
                    assigned_action=payload.assigned_action,
                    response_status="Pending",
                )
            )
            added += 1
    db.commit()
    return {"campaign_id": campaign_id, "assigned_added": added, "total_requested": len(payload.customer_ids)}


@router.post("/campaigns/{campaign_id}/outcomes", status_code=201)
def record_campaign_outcome(
    campaign_id: str,
    payload: CampaignOutcomeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "analyst"])),
):
    campaign = db.query(RetentionCampaign).filter(RetentionCampaign.campaign_id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    sub = db.query(Subscription).filter(Subscription.customer_id == payload.customer_id).first()
    monthly = float(sub.monthly_charges) if sub else 0.0
    est_saved = (
        payload.estimated_revenue_saved_inr
        if payload.estimated_revenue_saved_inr is not None
        else (round(monthly * 12.0, 2) if payload.retained else 0.0)
    )

    assignment = (
        db.query(CampaignCustomer)
        .filter(
            CampaignCustomer.campaign_id == campaign_id,
            CampaignCustomer.customer_id == payload.customer_id,
        )
        .first()
    )
    if assignment:
        assignment.response_status = payload.response_status
        assignment.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

    outcome = CampaignOutcome(
        outcome_id=str(uuid.uuid4()),
        campaign_id=campaign_id,
        customer_id=payload.customer_id,
        retained=payload.retained,
        intervention_cost_inr=payload.intervention_cost_inr,
        estimated_revenue_saved_inr=est_saved,
        notes=payload.notes,
    )
    db.add(outcome)
    db.commit()
    return {
        "outcome_id": outcome.outcome_id,
        "retained": outcome.retained,
        "estimated_revenue_saved_inr": outcome.estimated_revenue_saved_inr,
    }
