import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertOctagon,
  Filter,
  IndianRupee,
  RefreshCw,
  UserCheck,
  UserMinus,
  Users,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import apiService from '../services/api';
import { DashboardOverviewData } from '../types';
import { formatCompactINR, formatINR, formatNumber } from '../utils/formatters';

const RISK_COLORS: Record<string, string> = {
  High: '#DC2626',
  Medium: '#D97706',
  Low: '#16A34A',
};

export const ExecutiveOverview: React.FC = () => {
  const [data, setData] = useState<DashboardOverviewData | null>(null);
  const [loading, setLoading] = useState(true);

  // Spec Filters
  const [dateRange, setDateRange] = useState('all');
  const [contractType, setContractType] = useState('All');
  const [internetService, setInternetService] = useState('All');
  const [paymentMethod, setPaymentMethod] = useState('All');
  const [tenureMax, setTenureMax] = useState<number>(72);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiService.getDashboardOverview({
        date_range: dateRange !== 'all' ? dateRange : undefined,
        contract_type: contractType !== 'All' ? contractType : undefined,
        internet_service: internetService !== 'All' ? internetService : undefined,
        payment_method: paymentMethod !== 'All' ? paymentMethod : undefined,
        tenure_max: tenureMax < 72 ? tenureMax : undefined,
      });
      setData(res);
    } finally {
      setLoading(false);
    }
  }, [dateRange, contractType, internetService, paymentMethod, tenureMax]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const kpis = data?.kpis;

  const kpiCards = [
    {
      label: 'Total Customers',
      value: formatNumber(kpis?.total_customers),
      sub: 'IBM Telco portfolio',
      icon: Users,
      accent: 'text-blue-600 bg-blue-50',
    },
    {
      label: 'Active Customers',
      value: formatNumber(kpis?.active_customers),
      sub: 'Retained subscribers',
      icon: UserCheck,
      accent: 'text-emerald-600 bg-emerald-50',
    },
    {
      label: 'Churned Customers',
      value: formatNumber(kpis?.churned_customers),
      sub: 'Historical cancellations',
      icon: UserMinus,
      accent: 'text-red-600 bg-red-50',
    },
    {
      label: 'Churn Rate',
      value: `${(kpis?.churn_rate ?? 0).toFixed(2)}%`,
      sub: 'Observed cohort rate',
      icon: Activity,
      accent: 'text-amber-600 bg-amber-50',
    },
    {
      label: 'Monthly Revenue at Risk',
      value: formatCompactINR(kpis?.revenue_at_risk),
      sub: `of ${formatCompactINR(kpis?.total_monthly_revenue)} MRR`,
      icon: IndianRupee,
      accent: 'text-red-600 bg-red-50',
    },
    {
      label: 'High-Risk Customers',
      value: formatNumber(kpis?.high_risk_customers),
      sub: 'Probability ≥ 70%',
      icon: AlertOctagon,
      accent: 'text-red-600 bg-red-50',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Executive Overview</h1>
          <p className="text-sm text-slate-500">
            Portfolio churn health, expected monthly revenue at risk (₹), and risk segmentation across subscribers.
          </p>
        </div>
        <button
          onClick={loadOverview}
          className="inline-flex items-center gap-2 px-3.5 py-2 bg-white border border-slate-200 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50 shadow-2xs"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Filters */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-700 mb-3">
          <Filter className="w-3.5 h-3.5 text-blue-600" />
          <span>Portfolio Filters</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Tenure Window</label>
            <select
              value={dateRange}
              onChange={(e) => setDateRange(e.target.value)}
              className="w-full px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-800"
            >
              <option value="all">All Tenures</option>
              <option value="last_6m">Recent (0–6 Months)</option>
              <option value="last_12m">First Year (0–12 Months)</option>
              <option value="last_24m">Up to 24 Months</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Contract Type</label>
            <select
              value={contractType}
              onChange={(e) => setContractType(e.target.value)}
              className="w-full px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-800"
            >
              <option value="All">All Contracts</option>
              <option value="Month-to-month">Month-to-month</option>
              <option value="One year">One year</option>
              <option value="Two year">Two year</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Internet Service</label>
            <select
              value={internetService}
              onChange={(e) => setInternetService(e.target.value)}
              className="w-full px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-800"
            >
              <option value="All">All Services</option>
              <option value="Fiber optic">Fiber optic</option>
              <option value="DSL">DSL</option>
              <option value="No">No internet</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Payment Method</label>
            <select
              value={paymentMethod}
              onChange={(e) => setPaymentMethod(e.target.value)}
              className="w-full px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-800"
            >
              <option value="All">All Methods</option>
              <option value="Electronic check">Electronic check</option>
              <option value="Mailed check">Mailed check</option>
              <option value="Bank transfer (automatic)">Bank transfer (automatic)</option>
              <option value="Credit card (automatic)">Credit card (automatic)</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">
              Max Tenure: <span className="font-semibold text-slate-800">{tenureMax}m</span>
            </label>
            <input
              type="range"
              min={3}
              max={72}
              step={3}
              value={tenureMax}
              onChange={(e) => setTenureMax(Number(e.target.value))}
              className="w-full accent-blue-600 mt-2"
            />
          </div>
        </div>
      </div>

      {/* 6 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        {kpiCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">{card.label}</span>
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${card.accent}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div className="mt-2.5 text-xl font-bold text-slate-900">{card.value}</div>
              <div className="mt-0.5 text-[11px] text-slate-500">{card.sub}</div>
            </div>
          );
        })}
      </div>

      {/* Row 1 Charts: Churn Trend & Risk Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Churn Rate Trend Across Tenure Cohorts</h2>
          <p className="text-xs text-slate-500 mb-4">
            Actual observed churn vs ML predicted churn probability (%) by subscriber lifecycle tenure
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data?.monthly_churn_trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="cohort" tick={{ fontSize: 12, fill: '#64748B' }} />
                <YAxis unit="%" tick={{ fontSize: 12, fill: '#64748B' }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Legend />
                <Area
                  type="monotone"
                  dataKey="actual_churn_rate"
                  name="Actual Churn %"
                  stroke="#2563EB"
                  fill="#DBEAFE"
                  strokeWidth={2}
                />
                <Area
                  type="monotone"
                  dataKey="predicted_churn_rate"
                  name="Predicted Risk %"
                  stroke="#0D9488"
                  fill="#CCFBF1"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Customer Distribution by Risk Level</h2>
          <p className="text-xs text-slate-500 mb-4">Low (0–30%), Medium (31–70%), High (71–100%)</p>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data?.risk_distribution || []}
                  dataKey="count"
                  nameKey="risk"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={3}
                >
                  {(data?.risk_distribution || []).map((entry) => (
                    <Cell key={entry.risk} fill={RISK_COLORS[entry.risk] || '#64748B'} />
                  ))}
                </Pie>
                <Tooltip formatter={(val: number) => formatNumber(val)} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-3 gap-2 text-center mt-2 pt-2 border-t border-slate-100">
            {(data?.risk_distribution || []).map((r) => (
              <div key={r.risk}>
                <div className="text-xs font-semibold text-slate-700">{r.risk}</div>
                <div className="text-xs text-slate-500">{r.percentage}%</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Row 2 Charts: Contract, Segment Revenue at Risk, Payment Method */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Churn by Contract Type</h2>
          <p className="text-xs text-slate-500 mb-4">Month-to-month contracts drive highest churn</p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.churn_by_contract || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="contract_type" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Bar dataKey="churn_rate" name="Churn Rate %" fill="#2563EB" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Revenue at Risk by Customer Segment</h2>
          <p className="text-xs text-slate-500 mb-4">Expected monthly INR exposure per K-Means segment</p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.revenue_at_risk_by_segment || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis dataKey="segment" type="category" width={115} tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip formatter={(v: number) => formatINR(v)} />
                <Bar dataKey="revenue_at_risk" name="Revenue at Risk (₹)" fill="#DC2626" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Churn by Payment Method</h2>
          <p className="text-xs text-slate-500 mb-4">Electronic check vs automatic billing channels</p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.churn_by_payment_method || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis dataKey="payment_method" type="category" width={135} tick={{ fontSize: 10, fill: '#475569' }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Bar dataKey="churn_rate" name="Churn Rate %" fill="#0D9488" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ExecutiveOverview;
