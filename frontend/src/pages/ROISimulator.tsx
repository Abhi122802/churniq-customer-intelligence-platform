import React, { useEffect, useState } from 'react';
import { Calculator, IndianRupee, Sparkles, TrendingUp, Users } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import apiService from '../services/api';
import { ROISimulatorResult } from '../types';
import { formatCompactINR, formatINR, formatNumber } from '../utils/formatters';

export const ROISimulator: React.FC = () => {
  const [params, setParams] = useState({
    min_probability: 0.5,
    discount_pct: 15,
    outreach_cost_inr: 75,
    retention_lift_pct: 35,
    horizon_months: 12,
    contract_type: 'All',
    segment_name: 'All',
  });
  const [result, setResult] = useState<ROISimulatorResult | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiService
      .simulateRetentionROI(params)
      .then((res) => {
        if (active) setResult(res);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [params]);

  const summary = result?.summary;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Retention ROI Simulator</h1>
        <p className="text-sm text-slate-500">
          Model intervention budgets, discount offers, and probability cutoffs against the live scored subscriber portfolio (₹).
        </p>
      </div>

      {/* Controls */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
        <div className="flex items-center gap-2 text-xs font-bold text-slate-800 mb-4">
          <Calculator className="w-4 h-4 text-blue-600" />
          <span>Campaign Strategy Parameters</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-600 mb-1">
              Churn Probability Cutoff:{' '}
              <span className="text-blue-700 font-bold">{(params.min_probability * 100).toFixed(0)}%</span>
            </label>
            <input
              type="range"
              min={0.2}
              max={0.85}
              step={0.05}
              value={params.min_probability}
              onChange={(e) => setParams({ ...params, min_probability: Number(e.target.value) })}
              className="w-full accent-blue-600"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-600 mb-1">
              Expected Retention Lift:{' '}
              <span className="text-teal-700 font-bold">{params.retention_lift_pct}%</span>
            </label>
            <input
              type="range"
              min={5}
              max={80}
              step={5}
              value={params.retention_lift_pct}
              onChange={(e) => setParams({ ...params, retention_lift_pct: Number(e.target.value) })}
              className="w-full accent-teal-600"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-600 mb-1">
              Offer Discount (%): <span className="text-amber-700 font-bold">{params.discount_pct}%</span>
            </label>
            <input
              type="range"
              min={0}
              max={40}
              step={2.5}
              value={params.discount_pct}
              onChange={(e) => setParams({ ...params, discount_pct: Number(e.target.value) })}
              className="w-full accent-amber-600"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-600 mb-1">Outreach Cost / Customer (₹)</label>
            <input
              type="number"
              min={0}
              max={5000}
              step={25}
              value={params.outreach_cost_inr}
              onChange={(e) => setParams({ ...params, outreach_cost_inr: Number(e.target.value) })}
              className="w-full px-3 py-1.5 border border-slate-200 rounded-lg"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-600 mb-1">Horizon (Months)</label>
            <select
              value={params.horizon_months}
              onChange={(e) => setParams({ ...params, horizon_months: Number(e.target.value) })}
              className="w-full px-3 py-1.5 border border-slate-200 rounded-lg bg-slate-50"
            >
              <option value={6}>6 Months</option>
              <option value={12}>12 Months</option>
              <option value={24}>24 Months</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-600 mb-1">Contract Filter</label>
            <select
              value={params.contract_type}
              onChange={(e) => setParams({ ...params, contract_type: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-200 rounded-lg bg-slate-50"
            >
              <option value="All">All Contracts</option>
              <option value="Month-to-month">Month-to-month</option>
              <option value="One year">One year</option>
              <option value="Two year">Two year</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-600 mb-1">Segment Filter</label>
            <select
              value={params.segment_name}
              onChange={(e) => setParams({ ...params, segment_name: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-200 rounded-lg bg-slate-50"
            >
              <option value="All">All Segments</option>
              <option value="Loyal Champions">Loyal Champions</option>
              <option value="High-Value At-Risk">High-Value At-Risk</option>
              <option value="Early-Tenure Growth">Early-Tenure Growth</option>
              <option value="Budget Newcomers">Budget Newcomers</option>
            </select>
          </div>

          <div className="flex items-end">
            <div className="w-full p-2.5 rounded-lg bg-blue-50 border border-blue-200 text-[11px] text-blue-900">
              Profit-Maximizing Cutoff:{' '}
              <strong>{((summary?.optimal_threshold_by_net_savings ?? 0.5) * 100).toFixed(0)}%</strong> (
              {formatCompactINR(summary?.optimal_net_savings_inr)} net)
            </div>
          </div>
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Targeted Customers</span>
            <Users className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-1">{formatNumber(summary?.targeted_customers)}</div>
          <div className="text-[11px] text-slate-500">
            {summary?.expected_retained ?? 0} expected saves
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Gross Revenue Saved</span>
            <IndianRupee className="w-4 h-4 text-teal-600" />
          </div>
          <div className="text-2xl font-bold text-teal-700 mt-1">{formatCompactINR(summary?.gross_revenue_saved_inr)}</div>
          <div className="text-[11px] text-slate-500">Over {params.horizon_months}m horizon</div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Intervention Cost</span>
            <IndianRupee className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-bold text-amber-700 mt-1">
            {formatCompactINR(summary?.total_intervention_cost_inr)}
          </div>
          <div className="text-[11px] text-slate-500">
            Outreach + {params.discount_pct}% discount
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Net Retention Savings</span>
            <TrendingUp className="w-4 h-4 text-emerald-600" />
          </div>
          <div className={`text-2xl font-bold mt-1 ${(summary?.net_savings_inr ?? 0) >= 0 ? 'text-emerald-700' : 'text-red-600'}`}>
            {formatCompactINR(summary?.net_savings_inr)}
          </div>
          <div className="text-[11px] text-slate-500">
            Break-even lift: {summary?.breakeven_lift_pct ?? 0}%
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Simulated ROI</span>
            <Sparkles className="w-4 h-4 text-blue-600" />
          </div>
          <div className={`text-2xl font-bold mt-1 ${(summary?.roi_pct ?? 0) >= 0 ? 'text-blue-700' : 'text-red-600'}`}>
            {loading ? '...' : `${summary?.roi_pct ?? 0}%`}
          </div>
          <div className="text-[11px] text-slate-500">Net return on intervention ₹</div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Cutoff Sensitivity: Net Savings (₹) & ROI (%)</h2>
          <p className="text-xs text-slate-500 mb-4">
            Evaluate how tightening or loosening the target probability cutoff impacts net retention gain
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={result?.sensitivity_curve || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="threshold" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis yAxisId="left" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis yAxisId="right" orientation="right" unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip />
                <Legend />
                <ReferenceLine x={params.min_probability} yAxisId="left" stroke="#2563EB" strokeDasharray="4 4" />
                <Bar yAxisId="left" dataKey="net_savings_inr" name="Net Savings (₹)" fill="#16A34A" radius={[4, 4, 0, 0]} />
                <Line yAxisId="right" type="monotone" dataKey="roi_pct" name="ROI %" stroke="#2563EB" strokeWidth={2.5} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Projected Net Savings by Segment</h2>
          <p className="text-xs text-slate-500 mb-4">Expected net ₹ saved across targeted customer clusters</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={result?.segment_breakdown || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis dataKey="segment" type="category" width={130} tick={{ fontSize: 11, fill: '#334155' }} />
                <Tooltip formatter={(v: number) => formatINR(v)} />
                <Legend />
                <Bar dataKey="net_savings_inr" name="Net Savings (₹)" fill="#0D9488" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ROISimulator;
