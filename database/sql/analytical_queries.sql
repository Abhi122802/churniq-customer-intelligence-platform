-- ============================================================================
-- INTELLIGENT CUSTOMER ANALYTICS PLATFORM — ADVANCED ANALYTICAL SQL QUERIES
-- ============================================================================

-- 1. HIGH-VALUE CUSTOMERS AT RISK OF CHURN (Risk-Value Matrix Query)
-- Joins Customer, Feature Store, Churn Predictions, and CLV Predictions.
WITH latest_churn AS (
    SELECT 
        customer_id, 
        churn_probability, 
        risk_level, 
        top_shap_reasons,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY prediction_date DESC) as rn
    FROM churn_predictions
),
latest_clv AS (
    SELECT 
        customer_id, 
        predicted_clv_12m, 
        clv_tier,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY prediction_date DESC) as rn
    FROM clv_predictions
)
SELECT 
    c.customer_id,
    c.first_name || ' ' || c.last_name AS customer_name,
    c.email,
    c.subscription_type,
    c.location,
    cp.churn_probability,
    cp.risk_level,
    clv.predicted_clv_12m,
    clv.clv_tier,
    cp.top_shap_reasons
FROM customers c
INNER JOIN latest_churn cp ON c.customer_id = cp.customer_id AND cp.rn = 1
INNER JOIN latest_clv clv ON c.customer_id = clv.customer_id AND clv.rn = 1
WHERE cp.risk_level = 'High Risk'
  AND clv.clv_tier = 'High Value'
ORDER BY clv.predicted_clv_12m DESC, cp.churn_probability DESC;


-- 2. MONTHLY COHORT RETENTION ANALYSIS (Window Functions & Aggregations)
WITH customer_cohorts AS (
    SELECT 
        customer_id,
        DATE_TRUNC('month', signup_date) AS cohort_month
    FROM customers
),
monthly_activity AS (
    SELECT DISTINCT
        t.customer_id,
        DATE_TRUNC('month', t.transaction_date) AS activity_month
    FROM transactions t
)
SELECT 
    c.cohort_month,
    a.activity_month,
    COUNT(DISTINCT c.customer_id) AS cohort_size,
    COUNT(DISTINCT a.customer_id) AS active_customers,
    ROUND(
        (COUNT(DISTINCT a.customer_id)::DECIMAL / NULLIF(COUNT(DISTINCT c.customer_id), 0)) * 100, 2
    ) AS retention_rate_pct,
    EXTRACT(YEAR FROM AGE(a.activity_month, c.cohort_month)) * 12 + 
    EXTRACT(MONTH FROM AGE(a.activity_month, c.cohort_month)) AS period_number
FROM customer_cohorts c
JOIN monthly_activity a ON c.customer_id = a.customer_id
WHERE a.activity_month >= c.cohort_month
GROUP BY c.cohort_month, a.activity_month
ORDER BY c.cohort_month ASC, period_number ASC;


-- 3. CUSTOMER RFM FEATURE COMPUTATION CTE
WITH customer_tx_summary AS (
    SELECT 
        customer_id,
        MAX(transaction_date) AS last_purchase_date,
        COUNT(transaction_id) AS frequency,
        SUM(total_amount) AS total_monetary,
        AVG(total_amount) AS avg_order_value
    FROM transactions
    WHERE payment_status = 'Completed'
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT 
        c.customer_id,
        CURRENT_DATE - DATE(tx.last_purchase_date) AS recency_days,
        COALESCE(tx.frequency, 0) AS frequency,
        COALESCE(tx.total_monetary, 0.0) AS monetary,
        COALESCE(tx.avg_order_value, 0.0) AS avg_order_value,
        NTILE(5) OVER (ORDER BY (CURRENT_DATE - DATE(tx.last_purchase_date)) ASC) AS R_score,
        NTILE(5) OVER (ORDER BY COALESCE(tx.frequency, 0) DESC) AS F_score,
        NTILE(5) OVER (ORDER BY COALESCE(tx.total_monetary, 0) DESC) AS M_score
    FROM customers c
    LEFT JOIN customer_tx_summary tx ON c.customer_id = tx.customer_id
)
SELECT 
    customer_id,
    recency_days,
    frequency,
    monetary,
    avg_order_value,
    R_score,
    F_score,
    M_score,
    (R_score + F_score + M_score) / 3.0 AS rfm_composite_score
FROM rfm_scores;


-- 4. SEGMENT REVENUE & CHURN DISTRIBUTION SUMMARY
SELECT 
    cs.segment_name,
    COUNT(DISTINCT c.customer_id) AS total_customers,
    ROUND(SUM(COALESCE(f.rfm_monetary, 0))::numeric, 2) AS total_segment_revenue,
    ROUND(AVG(COALESCE(f.rfm_monetary, 0))::numeric, 2) AS avg_revenue_per_customer,
    ROUND(AVG(COALESCE(cp.churn_probability, 0.0))::numeric, 4) AS avg_churn_probability,
    COUNT(CASE WHEN cp.risk_level = 'High Risk' THEN 1 END) AS high_risk_count
FROM customer_segments cs
JOIN customers c ON cs.customer_id = c.customer_id
LEFT JOIN customer_features f ON c.customer_id = f.customer_id
LEFT JOIN churn_predictions cp ON c.customer_id = cp.customer_id
GROUP BY cs.segment_name
ORDER BY total_segment_revenue DESC;
