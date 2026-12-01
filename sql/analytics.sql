-- ============================================================================
-- Customer Churn Prediction & Retention Intelligence Platform
-- Analytical SQL Queries (CTEs, Window Functions, Cohort & ROI Analysis)
-- ============================================================================

-- 1. Latest Customer Risk Snapshot & Revenue at Risk (Window Function CTE)
WITH latest_predictions AS (
    SELECT
        cp.*,
        ROW_NUMBER() OVER (PARTITION BY cp.customer_id ORDER BY cp.predicted_at DESC) AS rn
    FROM churn_predictions cp
)
SELECT
    COUNT(*) AS total_customers,
    COUNT(*) FILTER (WHERE s.status = 'Active') AS active_customers,
    COUNT(*) FILTER (WHERE c.actual_churn = TRUE) AS churned_customers,
    ROUND(AVG(CASE WHEN c.actual_churn THEN 1.0 ELSE 0.0 END) * 100, 2) AS actual_churn_rate_pct,
    COUNT(*) FILTER (WHERE lp.risk_category = 'High') AS high_risk_customers,
    ROUND(SUM(lp.monthly_revenue_at_risk), 2) AS total_monthly_revenue_at_risk_inr
FROM customers c
JOIN subscriptions s ON c.customer_id = s.customer_id
LEFT JOIN latest_predictions lp ON c.customer_id = lp.customer_id AND lp.rn = 1;


-- 2. Churn Rate & Revenue at Risk by Contract Type & Internet Service
WITH latest_predictions AS (
    SELECT
        customer_id,
        churn_probability,
        risk_category,
        monthly_revenue_at_risk,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY predicted_at DESC) AS rn
    FROM churn_predictions
)
SELECT
    s.contract_type,
    cs.internet_service,
    COUNT(*) AS customer_count,
    ROUND(AVG(CASE WHEN c.actual_churn THEN 1.0 ELSE 0.0 END) * 100, 2) AS churn_rate_pct,
    ROUND(AVG(lp.churn_probability) * 100, 2) AS avg_predicted_prob_pct,
    ROUND(SUM(s.monthly_charges), 2) AS monthly_recurring_revenue_inr,
    ROUND(SUM(lp.monthly_revenue_at_risk), 2) AS monthly_revenue_at_risk_inr
FROM customers c
JOIN subscriptions s ON c.customer_id = s.customer_id
JOIN customer_services cs ON c.customer_id = cs.customer_id
LEFT JOIN latest_predictions lp ON c.customer_id = lp.customer_id AND lp.rn = 1
GROUP BY s.contract_type, cs.internet_service
ORDER BY churn_rate_pct DESC;


-- 3. Tenure Cohort Retention & Churn Curve
SELECT
    c.tenure_band,
    COUNT(*) AS customers_in_band,
    COUNT(*) FILTER (WHERE c.actual_churn = FALSE) AS retained_customers,
    COUNT(*) FILTER (WHERE c.actual_churn = TRUE) AS churned_customers,
    ROUND(AVG(CASE WHEN c.actual_churn THEN 0.0 ELSE 1.0 END) * 100, 2) AS retention_rate_pct,
    ROUND(AVG(s.monthly_charges), 2) AS avg_monthly_charges_inr,
    ROUND(SUM(s.total_charges), 2) AS cumulative_revenue_inr
FROM customers c
JOIN subscriptions s ON c.customer_id = s.customer_id
GROUP BY c.tenure_band
ORDER BY MIN(c.tenure_months);


-- 4. Payment Method & Auto-Pay Churn Impact
SELECT
    s.payment_method,
    COUNT(*) AS total_customers,
    COUNT(*) FILTER (WHERE c.actual_churn) AS churned_customers,
    ROUND(AVG(CASE WHEN c.actual_churn THEN 1.0 ELSE 0.0 END) * 100, 2) AS churn_rate_pct,
    ROUND(AVG(s.monthly_charges), 2) AS avg_monthly_charges_inr
FROM customers c
JOIN subscriptions s ON c.customer_id = s.customer_id
GROUP BY s.payment_method
ORDER BY churn_rate_pct DESC;


-- 5. High-Risk Customers Prioritized by Monthly Revenue at Risk
WITH latest_predictions AS (
    SELECT
        cp.*,
        ROW_NUMBER() OVER (PARTITION BY cp.customer_id ORDER BY cp.predicted_at DESC) AS rn
    FROM churn_predictions cp
)
SELECT
    c.customer_id,
    c.tenure_months,
    c.segment_name,
    s.contract_type,
    s.payment_method,
    s.monthly_charges AS monthly_charges_inr,
    lp.churn_probability,
    lp.risk_category,
    lp.monthly_revenue_at_risk AS monthly_revenue_at_risk_inr,
    lp.suggested_focus,
    lp.suggested_action
FROM customers c
JOIN subscriptions s ON c.customer_id = s.customer_id
JOIN latest_predictions lp ON c.customer_id = lp.customer_id AND lp.rn = 1
WHERE lp.risk_category = 'High'
ORDER BY lp.monthly_revenue_at_risk DESC, lp.churn_probability DESC
LIMIT 100;


-- 6. Retention Campaign Effectiveness & Net Revenue Saved (INR)
SELECT
    rc.campaign_id,
    rc.name AS campaign_name,
    rc.target_risk_tier,
    rc.status,
    COUNT(DISTINCT cc.customer_id) AS assigned_customers,
    COUNT(DISTINCT co.outcome_id) AS evaluated_outcomes,
    COUNT(DISTINCT co.outcome_id) FILTER (WHERE co.retained = TRUE) AS retained_count,
    ROUND(
        COALESCE(
            COUNT(DISTINCT co.outcome_id) FILTER (WHERE co.retained = TRUE)::NUMERIC
            / NULLIF(COUNT(DISTINCT co.outcome_id), 0) * 100,
            0
        ),
        2
    ) AS retention_success_rate_pct,
    ROUND(COALESCE(SUM(co.intervention_cost_inr), 0), 2) AS total_intervention_cost_inr,
    ROUND(COALESCE(SUM(co.estimated_revenue_saved_inr), 0), 2) AS estimated_revenue_saved_inr
FROM retention_campaigns rc
LEFT JOIN campaign_customers cc ON rc.campaign_id = cc.campaign_id
LEFT JOIN campaign_outcomes co ON rc.campaign_id = co.campaign_id
GROUP BY rc.campaign_id, rc.name, rc.target_risk_tier, rc.status
ORDER BY estimated_revenue_saved_inr DESC;
