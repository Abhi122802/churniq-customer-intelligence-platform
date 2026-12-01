export type RiskCategory = 'Low' | 'Medium' | 'High';

export interface AuthUser {
  user_id: string;
  email: string;
  full_name: string;
  role: 'admin' | 'analyst' | 'viewer';
  is_active: boolean;
}

export interface ShapDriver {
  feature: string;
  label: string;
  value: string | number;
  shap_value: number;
  direction: 'increases_risk' | 'decreases_risk';
}

export interface PredictionResult {
  prediction_id?: string;
  customer_id: string;
  churn_probability: number;
  risk_category: RiskCategory;
  confidence_score: number;
  monthly_revenue_at_risk: number;
  monthly_charges: number;
  segment_name?: string;
  suggested_retention_focus: string;
  suggested_action: string;
  shap_drivers: ShapDriver[];
  model_name?: string;
  model_version: string;
  calibration_brier_score?: number | null;
  predicted_at: string;
}

export interface CustomerListItem {
  customer_id: string;
  gender: string;
  senior_citizen: boolean;
  partner: boolean;
  dependents: boolean;
  tenure_months: number;
  tenure_band: string;
  segment_name?: string;
  contract_type: string;
  internet_service: string;
  payment_method: string;
  monthly_charges: number;
  total_charges: number;
  service_count: number;
  actual_churn: boolean;
  churn_probability: number;
  risk_category: RiskCategory;
  monthly_revenue_at_risk: number;
  suggested_focus?: string;
  suggested_action?: string;
  predicted_at?: string;
}

export interface DashboardOverviewData {
  kpis: {
    total_customers: number;
    active_customers: number;
    churned_customers: number;
    churn_rate: number;
    revenue_at_risk: number;
    high_risk_customers: number;
    total_monthly_revenue: number;
  };
  monthly_churn_trend: Array<{
    cohort: string;
    customers: number;
    actual_churn_rate: number;
    predicted_churn_rate: number;
  }>;
  churn_by_contract: Array<{
    contract_type: string;
    customers: number;
    churned: number;
    churn_rate: number;
    revenue_at_risk: number;
  }>;
  revenue_at_risk_by_segment: Array<{
    segment: string;
    customers: number;
    monthly_revenue: number;
    revenue_at_risk: number;
    churn_rate: number;
  }>;
  risk_distribution: Array<{
    risk: string;
    count: number;
    percentage: number;
  }>;
  churn_by_payment_method: Array<{
    payment_method: string;
    customers: number;
    churn_rate: number;
    avg_monthly_charges: number;
  }>;
}

export interface CampaignItem {
  campaign_id: string;
  name: string;
  description?: string;
  target_risk_tier: string;
  offer_type: string;
  status: string;
  budget_inr: number;
  created_by?: string;
  created_at: string;
  assigned_count: number;
  outcomes_recorded: number;
  retained_count: number;
  retention_rate_pct: number;
  intervention_cost_inr: number;
  estimated_revenue_saved_inr: number;
  assigned_customers: Array<{
    assignment_id: string;
    customer_id: string;
    assigned_action: string;
    response_status: string;
    monthly_charges: number;
    contract_type: string;
    assigned_at: string;
  }>;
}
