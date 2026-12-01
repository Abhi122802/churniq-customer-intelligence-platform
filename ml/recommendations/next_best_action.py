"""Next Best Action (NBA) Engine combining Churn, CLV, SHAP drivers, Contract, Segment, and Campaign Cost."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class ActionPlaybook:
    code: str
    title: str
    channel: str
    base_cost_inr: float
    expected_lift: float
    discount_pct: float = 0.0


PLAYBOOKS: Dict[str, ActionPlaybook] = {
    "priority_personal_outreach": ActionPlaybook(
        code="priority_personal_outreach",
        title="Priority personal outreach",
        channel="Dedicated Retention Specialist Call",
        base_cost_inr=350.0,
        expected_lift=0.45,
        discount_pct=0.05,
    ),
    "targeted_discount_simulation": ActionPlaybook(
        code="targeted_discount_simulation",
        title="Targeted discount simulation",
        channel="Personalized Offer + ROI Simulator",
        base_cost_inr=60.0,
        expected_lift=0.38,
        discount_pct=0.15,
    ),
    "technical_support_intervention": ActionPlaybook(
        code="technical_support_intervention",
        title="Technical support intervention",
        channel="Proactive Tech Care & Security Trial",
        base_cost_inr=160.0,
        expected_lift=0.36,
        discount_pct=0.0,
    ),
    "contract_upgrade_offer": ActionPlaybook(
        code="contract_upgrade_offer",
        title="Contract upgrade incentive",
        channel="1-Year / 2-Year Plan Migration Offer",
        base_cost_inr=120.0,
        expected_lift=0.34,
        discount_pct=0.10,
    ),
    "low_cost_automated_engagement": ActionPlaybook(
        code="low_cost_automated_engagement",
        title="Low-cost automated engagement",
        channel="Automated Email / SMS Nudge",
        base_cost_inr=20.0,
        expected_lift=0.20,
        discount_pct=0.0,
    ),
    "loyalty_engagement_campaign": ActionPlaybook(
        code="loyalty_engagement_campaign",
        title="Loyalty and engagement campaign",
        channel="VIP Rewards & Multi-Service Upsell",
        base_cost_inr=80.0,
        expected_lift=0.25,
        discount_pct=0.0,
    ),
    "lifecycle_nurture": ActionPlaybook(
        code="lifecycle_nurture",
        title="Automated lifecycle nurture",
        channel="Digital Newsletter & Self-Serve Tips",
        base_cost_inr=10.0,
        expected_lift=0.12,
        discount_pct=0.0,
    ),
}

PRICE_SENSITIVE_FEATURES = {"MonthlyCharges", "TotalCharges", "avg_monthly_spend", "charge_delta", "monthly_charge_band"}
SERVICE_ISSUE_FEATURES = {
    "TechSupport",
    "OnlineSecurity",
    "has_security_support",
    "InternetService",
    "DeviceProtection",
    "OnlineBackup",
    "service_count",
}
CONTRACT_PAYMENT_FEATURES = {"Contract", "is_month_to_month", "contract_months", "PaymentMethod", "is_auto_pay"}


class NextBestActionEngine:
    """
    Combines 6 customer & economic signals to select the profit-maximizing retention action:
      1. Churn probability & risk category
      2. Customer Lifetime Value (12M CLV & CLV tier)
      3. Main positive-risk churn drivers from SHAP
      4. Contract type (Month-to-month / One year / Two year)
      5. Customer segment (K-Means lifecycle cluster)
      6. Retention campaign cost & expected net ROI
    """

    def __init__(
        self,
        high_clv_cutoff: float = 1600.0,
        low_clv_cutoff: float = 650.0,
        horizon_months: int = 12,
    ) -> None:
        self.high_clv_cutoff = high_clv_cutoff
        self.low_clv_cutoff = low_clv_cutoff
        self.horizon_months = horizon_months

    def classify_clv_tier(self, clv_12m: float) -> str:
        if clv_12m >= self.high_clv_cutoff:
            return "High CLV"
        if clv_12m >= self.low_clv_cutoff:
            return "Mid CLV"
        return "Low CLV"

    def _detect_shap_theme(
        self,
        shap_drivers: List[Dict[str, Any]],
        monthly_charges: float,
        internet_service: str,
        tech_support: str,
        online_security: str,
        contract_type: str,
    ) -> str:
        pos_drivers = [d for d in shap_drivers if d.get("direction") == "increases_risk"]
        top_pos_features = [str(d.get("feature", "")) for d in pos_drivers[:3]]

        for feat in top_pos_features:
            if feat in SERVICE_ISSUE_FEATURES:
                return "service_issues"
            if feat in PRICE_SENSITIVE_FEATURES:
                return "price_sensitivity"
            if feat in CONTRACT_PAYMENT_FEATURES:
                return "contract_commitment"

        # Attribute fallback if SHAP list is empty or neutral
        if internet_service == "Fiber optic" and (tech_support == "No" or online_security == "No"):
            return "service_issues"
        if monthly_charges >= 75.0:
            return "price_sensitivity"
        if contract_type == "Month-to-month":
            return "contract_commitment"
        return "general_attrition"

    def _score_playbook(
        self,
        pb: ActionPlaybook,
        churn_prob: float,
        monthly_charges: float,
        clv_12m: float,
        custom_cost_multiplier: float = 1.0,
    ) -> Dict[str, Any]:
        # Expected 12M revenue at risk = monthly * horizon * churn_prob
        rev_at_risk_horizon = monthly_charges * self.horizon_months * churn_prob
        # For low-risk VIP loyalty, value includes retention + modest 8% upsell potential
        upsell_bonus = (monthly_charges * self.horizon_months * 0.08) if pb.code == "loyalty_engagement_campaign" else 0.0
        gross_saved = (rev_at_risk_horizon * pb.expected_lift) + upsell_bonus
        discount_cost = (monthly_charges * self.horizon_months * pb.discount_pct) * max(churn_prob, 0.20) * pb.expected_lift
        campaign_cost = (pb.base_cost_inr * custom_cost_multiplier) + discount_cost
        net_value = gross_saved - campaign_cost
        roi_pct = (net_value / campaign_cost * 100.0) if campaign_cost > 0 else 0.0

        return {
            "action_code": pb.code,
            "action_title": pb.title,
            "channel": pb.channel,
            "estimated_cost_inr": round(float(campaign_cost), 2),
            "expected_lift_pct": round(float(pb.expected_lift * 100.0), 1),
            "expected_gross_saved_inr": round(float(gross_saved), 2),
            "expected_net_value_inr": round(float(net_value), 2),
            "expected_roi_pct": round(float(roi_pct), 1),
        }

    def recommend(
        self,
        customer_id: str,
        churn_probability: float,
        monthly_charges: float,
        total_charges: float,
        contract_type: str,
        segment_name: str,
        shap_drivers: Optional[List[Dict[str, Any]]] = None,
        internet_service: str = "Fiber optic",
        tech_support: str = "No",
        online_security: str = "No",
        max_campaign_cost_inr: Optional[float] = None,
        cost_multiplier: float = 1.0,
    ) -> Dict[str, Any]:
        prob = max(0.0, min(1.0, float(churn_probability)))
        # Retainable 12M CLV potential (historical spend + 12M forward value if retained)
        clv_12m = float(total_charges) + float(monthly_charges) * self.horizon_months
        clv_tier = self.classify_clv_tier(clv_12m)
        risk_tier = "High" if prob >= 0.70 else ("Medium" if prob > 0.30 else "Low")
        drivers = shap_drivers or []
        top_driver = next((d for d in drivers if d.get("direction") == "increases_risk"), drivers[0] if drivers else None)
        top_driver_label = f"{top_driver.get('label')} ({top_driver.get('value')})" if top_driver else contract_type

        shap_theme = self._detect_shap_theme(
            shap_drivers=drivers,
            monthly_charges=monthly_charges,
            internet_service=internet_service,
            tech_support=tech_support,
            online_security=online_security,
            contract_type=contract_type,
        )

        # Evaluate all candidate playbooks economically
        scored = {
            code: self._score_playbook(pb, prob, monthly_charges, clv_12m, custom_cost_multiplier=cost_multiplier)
            for code, pb in PLAYBOOKS.items()
        }

        # Policy + Cost-ROI Decision Logic covering all core business situations
        if risk_tier == "Low":
            if clv_tier == "High CLV":
                chosen_code = "loyalty_engagement_campaign"
                situation = "Low churn risk + high CLV"
                priority = "P3 - Retention & Upsell"
            else:
                chosen_code = "lifecycle_nurture"
                situation = f"Low churn risk + {clv_tier}"
                priority = "P4 - Nurture"
        else:
            # Medium or High churn risk
            if clv_tier == "Low CLV":
                chosen_code = "low_cost_automated_engagement"
                situation = f"{risk_tier} churn risk + low CLV"
                priority = "P3 - Cost-Capped"
            elif risk_tier == "High" and clv_tier == "High CLV" and shap_theme not in ("service_issues", "price_sensitivity"):
                chosen_code = "priority_personal_outreach"
                situation = "High churn risk + high CLV"
                priority = "P1 - Critical"
            elif shap_theme == "service_issues":
                chosen_code = "technical_support_intervention"
                situation = f"{risk_tier} churn risk + service issues"
                priority = "P1 - Critical" if risk_tier == "High" else "P2 - High"
            elif shap_theme == "price_sensitivity":
                chosen_code = "targeted_discount_simulation"
                situation = f"{risk_tier} churn risk + price sensitivity"
                priority = "P1 - Critical" if risk_tier == "High" else "P2 - High"
            elif risk_tier == "High" and clv_tier == "High CLV":
                chosen_code = "priority_personal_outreach"
                situation = "High churn risk + high CLV"
                priority = "P1 - Critical"
            elif contract_type == "Month-to-month":
                chosen_code = "contract_upgrade_offer"
                situation = f"{risk_tier} churn risk + month-to-month"
                priority = "P2 - High"
            elif clv_tier == "High CLV":
                chosen_code = "priority_personal_outreach"
                situation = f"{risk_tier} churn risk + high CLV"
                priority = "P2 - High"
            else:
                chosen_code = "low_cost_automated_engagement"
                situation = f"{risk_tier} churn risk + {clv_tier}"
                priority = "P3 - Standard"

        # Cost-ROI guardrail: if chosen action exceeds budget cap or loses money on low-margin users, step down
        chosen = scored[chosen_code]
        budget_capped = False
        if max_campaign_cost_inr is not None and chosen["estimated_cost_inr"] > max_campaign_cost_inr:
            affordable = [s for s in scored.values() if s["estimated_cost_inr"] <= max_campaign_cost_inr]
            if affordable:
                chosen = max(affordable, key=lambda s: s["expected_net_value_inr"])
                chosen_code = chosen["action_code"]
                budget_capped = True

        if risk_tier in ("High", "Medium") and chosen["expected_net_value_inr"] < 0 and chosen_code != "low_cost_automated_engagement":
            chosen_code = "low_cost_automated_engagement"
            chosen = scored[chosen_code]
            situation = f"{risk_tier} churn risk + negative high-touch ROI"

        # Top 3 alternative actions sorted by net value
        alternatives = sorted(
            [v for k, v in scored.items() if k != chosen_code],
            key=lambda x: x["expected_net_value_inr"],
            reverse=True,
        )[:3]

        rationale = (
            f"{situation}: {prob * 100:.1f}% churn probability, {clv_tier} (₹{clv_12m:,.0f} 12M CLV), "
            f"segment '{segment_name}', contract '{contract_type}', primary SHAP driver '{top_driver_label}'. "
            f"Campaign cost ₹{chosen['estimated_cost_inr']:,.0f} yields projected net gain ₹{chosen['expected_net_value_inr']:,.0f} "
            f"({chosen['expected_roi_pct']:.0f}% ROI)."
        )
        if budget_capped:
            rationale += f" Adjusted to stay within ₹{max_campaign_cost_inr:,.0f} cost ceiling."

        return {
            "customer_id": customer_id,
            "churn_probability": round(prob, 4),
            "risk_category": risk_tier,
            "clv_12m_inr": round(clv_12m, 2),
            "clv_tier": clv_tier,
            "contract_type": contract_type,
            "segment_name": segment_name,
            "monthly_charges": round(float(monthly_charges), 2),
            "top_shap_driver": top_driver_label,
            "shap_theme": shap_theme,
            "situation_label": situation,
            "priority": priority,
            **chosen,
            "rationale": rationale,
            "alternative_actions": alternatives,
        }
