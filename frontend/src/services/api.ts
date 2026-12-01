import axios from 'axios';
import {
  AuthUser,
  CampaignItem,
  CustomerListItem,
  DashboardOverviewData,
  PredictionResult,
} from '../types';

const API_BASE_URL = (import.meta as any).env?.VITE_API_URL || 'http://localhost:8000/api';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 15000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('churniq_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const apiService = {
  getHealth: async () => {
    const res = await apiClient.get('/health');
    return res.data;
  },

  login: async (email: string, password: string): Promise<{ access_token: string; user: AuthUser }> => {
    const res = await apiClient.post('/auth/login', { email, password });
    return res.data;
  },

  getMe: async (): Promise<AuthUser> => {
    const res = await apiClient.get('/auth/me');
    return res.data;
  },

  getDashboardOverview: async (params?: Record<string, string | number | undefined>): Promise<DashboardOverviewData> => {
    const res = await apiClient.get('/dashboard/overview', { params });
    return res.data;
  },

  getCustomers: async (params?: Record<string, string | number | undefined>): Promise<{
    total: number;
    page: number;
    page_size: number;
    items: CustomerListItem[];
  }> => {
    const res = await apiClient.get('/customers', { params });
    return res.data;
  },

  getCustomerExportUrl: (params?: Record<string, string | undefined>): string => {
    const qs = new URLSearchParams();
    Object.entries(params || {}).forEach(([k, v]) => {
      if (v && v !== 'All') qs.set(k, v);
    });
    return `${API_BASE_URL}/customers/export?${qs.toString()}`;
  },

  getCustomer360: async (customerId: string) => {
    const res = await apiClient.get(`/customers/${encodeURIComponent(customerId)}`);
    return res.data;
  },

  predictSingle: async (payload: Record<string, unknown>): Promise<PredictionResult> => {
    const res = await apiClient.post('/predict', payload);
    return res.data;
  },

  getPredictionsHistory: async (params?: Record<string, string | number | undefined>) => {
    const res = await apiClient.get('/predictions', { params });
    return res.data;
  },

  getChurnAnalytics: async () => {
    const res = await apiClient.get('/analytics/churn');
    return res.data;
  },

  getSegmentsAnalytics: async () => {
    const res = await apiClient.get('/analytics/segments');
    return res.data;
  },

  getCampaigns: async (): Promise<CampaignItem[]> => {
    const res = await apiClient.get('/campaigns');
    return res.data;
  },

  createCampaign: async (payload: {
    name: string;
    description?: string;
    target_risk_tier: string;
    offer_type: string;
    status: string;
    budget_inr: number;
  }) => {
    const res = await apiClient.post('/campaigns', payload);
    return res.data;
  },

  updateCampaign: async (campaignId: string, payload: Record<string, unknown>) => {
    const res = await apiClient.patch(`/campaigns/${campaignId}`, payload);
    return res.data;
  },

  assignCustomersToCampaign: async (campaignId: string, customerIds: string[], assignedAction: string) => {
    const res = await apiClient.post(`/campaigns/${campaignId}/assign`, {
      customer_ids: customerIds,
      assigned_action: assignedAction,
    });
    return res.data;
  },

  recordCampaignOutcome: async (
    campaignId: string,
    payload: {
      customer_id: string;
      retained: boolean;
      response_status: string;
      intervention_cost_inr: number;
      notes?: string;
    }
  ) => {
    const res = await apiClient.post(`/campaigns/${campaignId}/outcomes`, payload);
    return res.data;
  },

  getModelMetrics: async () => {
    const res = await apiClient.get('/model/metrics');
    return res.data;
  },

  simulateRetentionROI: async (payload: {
    min_probability: number;
    discount_pct: number;
    outreach_cost_inr: number;
    retention_lift_pct: number;
    horizon_months: number;
    contract_type: string;
    segment_name: string;
  }) => {
    const res = await apiClient.post('/analytics/roi-simulator', payload);
    return res.data;
  },

  getCLVAnalysis: async () => {
    const res = await apiClient.get('/analytics/clv');
    return res.data;
  },

  getThresholdAndCalibration: async (payload: {
    fn_cost_inr: number;
    fp_cost_inr: number;
    retention_lift: number;
    selected_threshold: number;
  }) => {
    const res = await apiClient.post('/model/threshold-analysis', payload);
    return res.data;
  },

  getAdvancedMonitoring: async (scenario = 'current_db') => {
    const res = await apiClient.get('/model/monitoring', { params: { scenario } });
    return res.data;
  },

  getCampaignEffectiveness: async () => {
    const res = await apiClient.get('/campaigns/analytics');
    return res.data;
  },

  getNBAPortfolio: async (params?: Record<string, string | number | undefined>) => {
    const res = await apiClient.get('/nba/portfolio', { params });
    return res.data;
  },

  evaluateNBA: async (payload: Record<string, unknown>) => {
    const res = await apiClient.post('/nba/evaluate', payload);
    return res.data;
  },
};

export default apiService;
