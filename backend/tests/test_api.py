from fastapi.testclient import TestClient

from app.main import app


def test_dashboard_overview_and_filters():
    with TestClient(app) as client:
        res = client.get("/api/dashboard/overview")
        assert res.status_code == 200
        data = res.json()
        assert data["kpis"]["total_customers"] == 7043
        assert data["kpis"]["high_risk_customers"] > 0
        assert len(data["churn_by_contract"]) == 3

        filtered = client.get("/api/dashboard/overview?contract_type=Month-to-month")
        assert filtered.status_code == 200
        assert filtered.json()["kpis"]["total_customers"] < 7043


def test_customers_listing_export_and_customer_360():
    with TestClient(app) as client:
        res = client.get("/api/customers?risk_category=High&page=1&page_size=5")
        assert res.status_code == 200
        payload = res.json()
        assert len(payload["items"]) == 5
        first_id = payload["items"][0]["customer_id"]

        c360 = client.get(f"/api/customers/{first_id}")
        assert c360.status_code == 200
        c360_data = c360.json()
        assert c360_data["profile"]["customer_id"] == first_id
        assert len(c360_data["latest_prediction"]["shap_drivers"]) > 0

        csv_res = client.get("/api/customers/export?risk_category=High")
        assert csv_res.status_code == 200
        assert "customer_id,risk_category" in csv_res.text


def test_single_and_batch_predictions():
    with TestClient(app) as client:
        single = client.post(
            "/api/predict",
            json={
                "Contract": "Month-to-month",
                "InternetService": "Fiber optic",
                "tenure": 2,
                "MonthlyCharges": 92.5,
                "TotalCharges": 185.0,
                "PaymentMethod": "Electronic check",
            },
        )
        assert single.status_code == 200
        pred = single.json()
        assert pred["risk_category"] in ("Low", "Medium", "High")
        assert len(pred["shap_drivers"]) > 0

        batch = client.post("/api/predict/batch", json={"customer_ids": ["7590-VHVEG", "5575-GNVDE"]})
        assert batch.status_code == 200
        assert len(batch.json()) == 2

        hist = client.get("/api/predictions?page=1&page_size=5")
        assert hist.status_code == 200
        assert hist.json()["total"] >= 7043


def test_analytics_and_model_metrics():
    with TestClient(app) as client:
        churn = client.get("/api/analytics/churn")
        assert churn.status_code == 200
        assert len(churn.json()["by_contract"]) == 3

        segs = client.get("/api/analytics/segments")
        assert segs.status_code == 200
        assert len(segs.json()["segmentation"]["segments"]) >= 3

        metrics = client.get("/api/model/metrics")
        assert metrics.status_code == 200
        assert len(metrics.json()["model_comparisons"]) == 5


def test_auth_and_campaign_lifecycle():
    with TestClient(app) as client:
        # Unauthenticated campaign creation must be rejected
        unauth = client.post(
            "/api/campaigns",
            json={"name": "Unauthorized Test", "target_risk_tier": "High", "offer_type": "Discount"},
        )
        assert unauth.status_code == 401

        # Login as analyst
        login_res = client.post(
            "/api/auth/login",
            json={"email": "analyst@churniq.ai", "password": "Analyst@123"},
        )
        assert login_res.status_code == 200
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        created = client.post(
            "/api/campaigns",
            headers=headers,
            json={
                "name": "Pytest Retention Shield",
                "target_risk_tier": "High",
                "offer_type": "15% Annual Plan Upgrade",
                "budget_inr": 25000.0,
            },
        )
        assert created.status_code == 201
        camp_id = created.json()["campaign_id"]

        assigned = client.post(
            f"/api/campaigns/{camp_id}/assign",
            headers=headers,
            json={"customer_ids": ["7590-VHVEG"], "assigned_action": "1-year renewal call"},
        )
        assert assigned.status_code == 201
        assert assigned.json()["assigned_added"] == 1

        outcome = client.post(
            f"/api/campaigns/{camp_id}/outcomes",
            headers=headers,
            json={
                "customer_id": "7590-VHVEG",
                "retained": True,
                "response_status": "Retained",
                "intervention_cost_inr": 100.0,
                "notes": "Accepted annual renewal",
            },
        )
        assert outcome.status_code == 201
        assert outcome.json()["retained"] is True


def test_five_advanced_intelligence_endpoints():
    with TestClient(app) as client:
        # 1. Retention ROI Simulator
        roi = client.post(
            "/api/analytics/roi-simulator",
            json={
                "min_probability": 0.5,
                "discount_pct": 15.0,
                "outreach_cost_inr": 75.0,
                "retention_lift_pct": 35.0,
                "horizon_months": 12,
                "contract_type": "All",
                "segment_name": "All",
            },
        )
        assert roi.status_code == 200
        roi_data = roi.json()
        assert roi_data["summary"]["targeted_customers"] > 0
        assert len(roi_data["sensitivity_curve"]) == 14

        # 2. Customer Lifetime Value Analysis
        clv = client.get("/api/analytics/clv")
        assert clv.status_code == 200
        clv_data = clv.json()
        assert clv_data["kpis"]["total_expected_12m_forward_clv_inr"] > 0
        assert len(clv_data["clv_risk_matrix"]) == 9
        assert len(clv_data["top_high_value_at_risk"]) > 0

        # 3. Probability Calibration & Threshold Optimization
        thresh = client.post(
            "/api/model/threshold-analysis",
            json={
                "fn_cost_inr": 2500.0,
                "fp_cost_inr": 250.0,
                "retention_lift": 0.40,
                "selected_threshold": 0.45,
            },
        )
        assert thresh.status_code == 200
        t_data = thresh.json()
        assert len(t_data["calibration_comparison"]["summary"]) == 3
        assert len(t_data["threshold_sweep"]["sweep"]) == 17
        assert t_data["selected_metrics"]["threshold"] == 0.45

        # 4. Advanced Model Monitoring
        mon = client.get("/api/model/monitoring?scenario=simulated_price_shift")
        assert mon.status_code == 200
        m_data = mon.json()
        assert m_data["overall_status"] in ("Watch", "Drift Alert")
        assert len(m_data["categorical_drift"]) == 4
        assert len(m_data["slice_health"]) > 0

        # 5. Campaign Effectiveness Analytics
        camp_eff = client.get("/api/campaigns/analytics")
        assert camp_eff.status_code == 200
        ce_data = camp_eff.json()
        assert ce_data["kpis"]["total_assigned"] > 0
        assert len(ce_data["funnel"]) == 4
        assert len(ce_data["by_campaign"]) >= 3


def test_next_best_action_endpoints():
    with TestClient(app) as client:
        port = client.get("/api/nba/portfolio?page=1&page_size=5")
        assert port.status_code == 200
        p_data = port.json()
        assert p_data["kpis"]["total_evaluated"] == 7043
        assert len(p_data["playbook_summary"]) >= 4
        assert len(p_data["items"]) == 5

        eval_res = client.post(
            "/api/nba/evaluate",
            json={
                "customer_id": "SIM-1",
                "churn_probability": 0.85,
                "monthly_charges": 95.0,
                "total_charges": 3200.0,
                "contract_type": "Month-to-month",
                "segment_name": "High-Value At-Risk",
                "top_driver_feature": "Contract",
            },
        )
        assert eval_res.status_code == 200
        e_data = eval_res.json()
        assert e_data["action_code"] == "priority_personal_outreach"
        assert len(e_data["alternative_actions"]) == 3

        c360 = client.get("/api/customers/7590-VHVEG")
        assert c360.status_code == 200
        assert c360.json()["next_best_action"]["action_code"] is not None


