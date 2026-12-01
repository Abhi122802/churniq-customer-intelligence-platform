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

export interface PredictionHistoryItem {
  prediction_id: string;
  customer_id: string;
  model_version: string;
  churn_probability: number;
  risk_category: RiskCategory;
  confidence_score: number;
  monthly_revenue_at_risk: number;
  suggested_focus?: string;
  suggested_action?: string;
  shap_drivers?: ShapDriver[];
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

export interface NextBestActionAlternative {
  action_code: string;
  action_title: string;
  channel: string;
  estimated_cost_inr: number;
  expected_lift_pct: number;
  expected_gross_saved_inr: number;
  expected_net_value_inr: number;
  expected_roi_pct: number;
}

export interface NextBestActionItem extends NextBestActionAlternative {
  customer_id: string;
  churn_probability: number;
  risk_category: RiskCategory;
  clv_12m_inr: number;
  clv_tier: string;
  contract_type: string;
  segment_name: string;
  monthly_charges: number;
  top_shap_driver: string;
  shap_theme: string;
  situation_label: string;
  priority: string;
  rationale: string;
  alternative_actions: NextBestActionAlternative[];
}

export interface NBAPortfolioResponse {
  kpis: {
    total_evaluated: number;
    matching_customers: number;
    total_campaign_cost_inr: number;
    total_expected_gross_saved_inr: number;
    total_expected_net_value_inr: number;
    portfolio_roi_pct: number;
    p1_critical_count: number;
  };
  playbook_summary: Array<{
    action_code: string;
    action_title: string;
    channel: string;
    customers: number;
    total_cost_inr: number;
    total_gross_saved_inr: number;
    total_net_value_inr: number;
    avg_roi_pct: number;
  }>;
  page: number;
  page_size: number;
  total: number;
  items: NextBestActionItem[];
}

export interface Customer360Data {
  profile: CustomerListItem;
  services: Record<string, string | number>;
  billing_summary: {
    paperless_billing: boolean;
    payment_method: string;
    monthly_charges: number;
    total_charges: number;
    estimated_12m_clv: number;
    recent_records: Array<{
      billing_id: string;
      billing_period: string;
      amount_inr: number;
      payment_status: string;
    }>;
  };
  latest_prediction?: PredictionResult | null;
  next_best_action?: NextBestActionItem | null;
  prediction_history: Array<{
    prediction_id: string;
    churn_probability: number;
    risk_category: RiskCategory;
    model_version: string;
    suggested_focus?: string;
    predicted_at: string;
  }>;
  campaign_assignments: Array<{
    assignment_id: string;
    campaign_id: string;
    campaign_name: string;
    offer_type: string;
    assigned_action: string;
    response_status: string;
    assigned_at: string;
  }>;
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

export interface ChurnAnalyticsCategory {
  category: string;
  customers: number;
  churned: number;
  churn_rate: number;
  avg_predicted_prob: number;
  avg_monthly_charges: number;
}

export interface ChurnAnalyticsData {
  by_tenure: ChurnAnalyticsCategory[];
  by_contract: ChurnAnalyticsCategory[];
  by_monthly_charges: ChurnAnalyticsCategory[];
  by_payment_method: ChurnAnalyticsCategory[];
  by_internet_service: ChurnAnalyticsCategory[];
  by_service_addons: ChurnAnalyticsCategory[];
}

export interface SegmentsAnalyticsData {
  segmentation: {
    optimal_k: number;
    best_silhouette_score: number;
    segments: Array<{
      cluster_id: number;
      segment_name: string;
      customer_count: number;
      share_pct: number;
      avg_tenure_months: number;
      avg_monthly_charges: number;
      avg_total_charges: number;
      avg_service_count: number;
      churn_rate: number;
    }>;
  };
  tenure_distribution: Array<{
    bin: string;
    retained: number;
    churned: number;
    retention_rate: number;
  }>;
  monthly_charges_distribution: Array<{
    band: string;
    customers: number;
    churn_rate: number;
  }>;
  contract_distribution: Array<{
    contract_type: string;
    customers: number;
    share_pct: number;
    avg_monthly_charges: number;
  }>;
  payment_behavior: Array<{
    payment_method: string;
    customers: number;
    auto_pay: boolean;
    avg_tenure: number;
    avg_monthly_charges: number;
    churn_rate: number;
  }>;
  clv_estimates: Array<{
    segment: string;
    customers: number;
    avg_clv_inr: number;
    total_clv_inr: number;
  }>;
}

export interface CLVAnalysisData {
  kpis: {
    total_historical_revenue_inr: number;
    total_expected_12m_forward_clv_inr: number;
    total_expected_24m_forward_clv_inr: number;
    total_12m_clv_at_risk_inr: number;
    avg_customer_12m_clv_inr: number;
    high_value_high_risk_count: number;
  };
  clv_tiers: Array<{
    tier: string;
    customers: number;
    share_pct: number;
    avg_tenure: number;
    avg_monthly_charges: number;
    avg_12m_clv: number;
    total_12m_clv: number;
    clv_at_risk_12m: number;
    churn_rate: number;
  }>;
  clv_risk_matrix: Array<{
    value_tier: string;
    risk_category: RiskCategory;
    customers: number;
    monthly_revenue_inr: number;
    clv_at_risk_12m_inr: number;
    strategy: string;
  }>;
  clv_by_contract: Array<{
    contract_type: string;
    customers: number;
    avg_historical_clv: number;
    avg_expected_12m_clv: number;
    avg_expected_24m_clv: number;
    total_12m_clv_at_risk: number;
  }>;
  top_high_value_at_risk: Array<{
    customer_id: string;
    segment_name: string;
    contract_type: string;
    tenure_months: number;
    monthly_charges: number;
    clv_12m_total: number;
    clv_at_risk_12m: number;
    churn_probability: number;
    suggested_action: string;
  }>;
}

export interface ROISimulatorResult {
  summary: {
    targeted_customers: number;
    expected_churners: number;
    expected_retained: number;
    gross_revenue_saved_inr: number;
    total_intervention_cost_inr: number;
    net_savings_inr: number;
    roi_pct: number;
    breakeven_lift_pct: number;
    optimal_threshold_by_net_savings: number;
    optimal_net_savings_inr: number;
  };
  sensitivity_curve: Array<{
    threshold: number;
    net_savings_inr: number;
    roi_pct: number;
  }>;
  segment_breakdown: Array<{
    segment: string;
    targeted_customers: number;
    expected_retained: number;
    net_savings_inr: number;
    roi_pct: number;
  }>;
}

export interface ModelComparisonEntry {
  model_name: string;
  is_champion: boolean;
  test_roc_auc_95ci: [number, number];
  test: {
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
    roc_auc: number;
    pr_auc: number;
    brier_score: number;
    ece?: number;
    confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
    calibration_curve: Array<{ bin_index: number; mean_predicted_prob: number; fraction_of_positives: number }>;
  };
}

export interface CalibrationPoint {
  mean_predicted_prob: number;
  fraction_of_positives: number;
}

export interface CalibrationComparison {
  recommended_calibrator: string;
  summary: Array<{
    method: string;
    brier_score: number;
    log_loss: number;
    ece: number;
    mce: number;
    roc_auc: number;
  }>;
  curves: Record<string, CalibrationPoint[]>;
}

export interface ModelMetricsData {
  model_version: string;
  champion_model: string;
  splits: { train_rows: number; val_rows: number; test_rows: number };
  model_comparisons: ModelComparisonEntry[];
  calibration_comparison?: CalibrationComparison;
  threshold_sweep?: {
    optimal_f1_threshold: number;
    optimal_net_savings_threshold: number;
    sweep: Array<{
      threshold: number;
      precision: number;
      recall: number;
      f1_score: number;
      net_savings_inr: number;
    }>;
  };
  global_feature_importance: Array<{ feature: string; label: string; mean_abs_shap: number }>;
}

export interface ThresholdAnalysisData {
  calibration_comparison: CalibrationComparison;
  threshold_sweep: NonNullable<ModelMetricsData['threshold_sweep']>;
  selected_metrics: {
    precision: number;
    recall: number;
    f1_score: number;
    confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
  };
}

export interface NumericalDriftDetail {
  feature: string;
  ref_mean: number;
  current_mean: number;
  psi: number;
  wasserstein_distance: number;
  severity: string;
  drift_detected: boolean;
  histogram: Array<{ bin_label: string; baseline_pct: number; current_pct: number }>;
}

export interface CategoricalDriftDetail {
  feature: string;
  chi2_statistic: number;
  p_value: number;
  tvd: number;
  psi: number;
  severity: string;
  drift_detected: boolean;
}

export interface MonitoringData {
  scenario: string;
  sample_size: number;
  baseline_size: number;
  overall_status: string;
  active_alerts: Array<{ type: string; target: string; psi: number; severity: string }>;
  numerical_drift: { feature_details: NumericalDriftDetail[] };
  categorical_drift: CategoricalDriftDetail[];
  prediction_drift: {
    psi: number;
    status: string;
    baseline_mean_prob: number;
    current_mean_prob: number;
    risk_tier_shift: Array<{ tier: string; baseline_pct: number; current_pct: number }>;
  };
  slice_health: Array<{
    dimension: string;
    slice: string;
    samples: number;
    actual_churn_pct: number;
    predicted_prob_pct: number;
    f1_score: number;
    roc_auc: number | null;
    health: string;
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

export interface CampaignEffectivenessData {
  kpis: {
    total_assigned: number;
    total_outcomes: number;
    retained_customers: number;
    win_rate_pct: number;
    total_cost_inr: number;
    total_revenue_saved_inr: number;
    net_gain_inr: number;
    overall_roi_pct: number;
    cost_per_retained_inr: number;
  };
  funnel: Array<{ stage: string; count: number }>;
  by_response_status: Array<{ status: string; count: number; share_pct: number }>;
  by_campaign: Array<{
    campaign_id: string;
    name: string;
    offer_type: string;
    target_risk_tier: string;
    retention_rate_pct: number;
    intervention_cost_inr: number;
    estimated_revenue_saved_inr: number;
    net_gain_inr: number;
    roi_pct: number;
  }>;
  by_risk_tier: Array<{
    risk_tier: string;
    outcomes: number;
    retained: number;
    win_rate_pct: number;
    net_gain_inr: number;
  }>;
}
