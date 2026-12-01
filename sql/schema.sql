-- ============================================================================
-- Customer Churn Prediction & Retention Intelligence Platform
-- PostgreSQL Relational Schema (DDL)
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Application Users (Authentication & Role-Based Permissions)
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'analyst' CHECK (role IN ('admin', 'analyst', 'viewer')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. Customers (Core Demographic & Lifecycle Attributes)
CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(50) PRIMARY KEY,
    gender VARCHAR(20) NOT NULL,
    senior_citizen BOOLEAN NOT NULL DEFAULT FALSE,
    partner BOOLEAN NOT NULL DEFAULT FALSE,
    dependents BOOLEAN NOT NULL DEFAULT FALSE,
    tenure_months INTEGER NOT NULL DEFAULT 0 CHECK (tenure_months >= 0),
    tenure_band VARCHAR(20) NOT NULL,
    segment_name VARCHAR(60),
    actual_churn BOOLEAN NOT NULL DEFAULT FALSE,
    signup_date DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_customers_segment ON customers (segment_name);
CREATE INDEX IF NOT EXISTS idx_customers_tenure ON customers (tenure_months);

-- 3. Subscriptions (Contract, Billing Preference & Pricing)
CREATE TABLE IF NOT EXISTS subscriptions (
    subscription_id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    contract_type VARCHAR(30) NOT NULL CHECK (contract_type IN ('Month-to-month', 'One year', 'Two year')),
    paperless_billing BOOLEAN NOT NULL DEFAULT FALSE,
    payment_method VARCHAR(60) NOT NULL,
    monthly_charges NUMERIC(10, 2) NOT NULL CHECK (monthly_charges >= 0),
    total_charges NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (total_charges >= 0),
    monthly_charge_band VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Churned', 'Paused')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_subscriptions_customer ON subscriptions (customer_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_contract ON subscriptions (contract_type);
CREATE INDEX IF NOT EXISTS idx_subscriptions_payment ON subscriptions (payment_method);

-- 4. Customer Services (Add-on Service Matrix)
CREATE TABLE IF NOT EXISTS customer_services (
    service_record_id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL UNIQUE REFERENCES customers(customer_id) ON DELETE CASCADE,
    phone_service VARCHAR(30) NOT NULL,
    multiple_lines VARCHAR(30) NOT NULL,
    internet_service VARCHAR(30) NOT NULL,
    online_security VARCHAR(30) NOT NULL,
    online_backup VARCHAR(30) NOT NULL,
    device_protection VARCHAR(30) NOT NULL,
    tech_support VARCHAR(30) NOT NULL,
    streaming_tv VARCHAR(30) NOT NULL,
    streaming_movies VARCHAR(30) NOT NULL,
    service_count INTEGER NOT NULL DEFAULT 0,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_services_internet ON customer_services (internet_service);

-- 5. Billing Records (Ledger Entries)
CREATE TABLE IF NOT EXISTS billing_records (
    billing_id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    billing_period DATE NOT NULL,
    amount_inr NUMERIC(10, 2) NOT NULL CHECK (amount_inr >= 0),
    payment_method VARCHAR(60) NOT NULL,
    payment_status VARCHAR(20) NOT NULL DEFAULT 'Paid' CHECK (payment_status IN ('Paid', 'Pending', 'Failed')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_billing_customer_period ON billing_records (customer_id, billing_period DESC);

-- 6. Support Tickets (Extension Table for Support Ticket Integration)
CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    category VARCHAR(80) NOT NULL,
    priority VARCHAR(20) NOT NULL DEFAULT 'Medium' CHECK (priority IN ('Low', 'Medium', 'High', 'Critical')),
    status VARCHAR(30) NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'In Progress', 'Resolved', 'Closed')),
    subject VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_tickets_customer ON support_tickets (customer_id);

-- 7. Model Versions (Registry & Evaluation Metadata)
CREATE TABLE IF NOT EXISTS model_versions (
    model_version_id VARCHAR(36) PRIMARY KEY,
    version_tag VARCHAR(40) UNIQUE NOT NULL,
    algorithm VARCHAR(60) NOT NULL,
    accuracy NUMERIC(6, 4),
    precision_score NUMERIC(6, 4),
    recall_score NUMERIC(6, 4),
    f1_score NUMERIC(6, 4),
    roc_auc NUMERIC(6, 4),
    pr_auc NUMERIC(6, 4),
    brier_score NUMERIC(6, 4),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    metrics_payload JSONB,
    trained_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 8. Churn Predictions (Append-Only Prediction History — Never Overwrite)
CREATE TABLE IF NOT EXISTS churn_predictions (
    prediction_id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    model_version VARCHAR(40) NOT NULL,
    churn_probability NUMERIC(6, 4) NOT NULL CHECK (churn_probability >= 0 AND churn_probability <= 1),
    risk_category VARCHAR(15) NOT NULL CHECK (risk_category IN ('Low', 'Medium', 'High')),
    confidence_score NUMERIC(6, 4) NOT NULL DEFAULT 0.0,
    monthly_revenue_at_risk NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    suggested_focus VARCHAR(80),
    suggested_action VARCHAR(255),
    shap_drivers JSONB,
    predicted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_predictions_customer_ts ON churn_predictions (customer_id, predicted_at DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_risk ON churn_predictions (risk_category, churn_probability DESC);

-- 9. Retention Campaigns
CREATE TABLE IF NOT EXISTS retention_campaigns (
    campaign_id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    description TEXT,
    target_risk_tier VARCHAR(15) NOT NULL DEFAULT 'High' CHECK (target_risk_tier IN ('Low', 'Medium', 'High', 'All')),
    offer_type VARCHAR(100) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'Active' CHECK (status IN ('Draft', 'Active', 'Paused', 'Completed')),
    budget_inr NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    created_by VARCHAR(120),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 10. Campaign Customers (Customer-to-Campaign Assignments)
CREATE TABLE IF NOT EXISTS campaign_customers (
    assignment_id VARCHAR(36) PRIMARY KEY,
    campaign_id VARCHAR(36) NOT NULL REFERENCES retention_campaigns(campaign_id) ON DELETE CASCADE,
    customer_id VARCHAR(50) NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    assigned_action VARCHAR(160) NOT NULL,
    response_status VARCHAR(30) NOT NULL DEFAULT 'Pending'
        CHECK (response_status IN ('Pending', 'Contacted', 'Accepted Offer', 'Retained', 'Churned', 'Declined')),
    assigned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (campaign_id, customer_id)
);

CREATE INDEX IF NOT EXISTS idx_campaign_customers_campaign ON campaign_customers (campaign_id);
CREATE INDEX IF NOT EXISTS idx_campaign_customers_customer ON campaign_customers (customer_id);

-- 11. Campaign Outcomes (Measured Retention Results & Revenue Saved)
CREATE TABLE IF NOT EXISTS campaign_outcomes (
    outcome_id VARCHAR(36) PRIMARY KEY,
    campaign_id VARCHAR(36) NOT NULL REFERENCES retention_campaigns(campaign_id) ON DELETE CASCADE,
    customer_id VARCHAR(50) NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    retained BOOLEAN NOT NULL,
    intervention_cost_inr NUMERIC(10, 2) NOT NULL DEFAULT 0.0,
    estimated_revenue_saved_inr NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    notes TEXT,
    recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_campaign_outcomes_campaign ON campaign_outcomes (campaign_id);
