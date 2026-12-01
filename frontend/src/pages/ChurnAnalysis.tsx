import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import apiService from '../services/api';
import { ChurnAnalyticsData } from '../types';
import { formatINR } from '../utils/formatters';

export const ChurnAnalysis: React.FC = () => {
  const [data, setData] = useState<ChurnAnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiService
      .getChurnAnalytics()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-sm text-slate-500 p-8">Loading deep churn factor analytics...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Churn Analysis</h1>
        <p className="text-sm text-slate-500">
          Diagnosing the structural, pricing, payment, and service drivers behind subscriber attrition.
        </p>
      </div>

      {/* Tenure & Contract */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Churn Rate by Tenure Band</h2>
          <p className="text-xs text-slate-500 mb-4">Actual churn % vs average predicted risk % across tenure</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.by_tenure || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="category" tick={{ fontSize: 12, fill: '#64748B' }} />
                <YAxis unit="%" tick={{ fontSize: 12, fill: '#64748B' }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Legend />
                <Line type="monotone" dataKey="churn_rate" name="Actual Churn %" stroke="#DC2626" strokeWidth={2.5} />
                <Line
                  type="monotone"
                  dataKey="avg_predicted_prob"
                  name="Predicted Risk %"
                  stroke="#2563EB"
                  strokeWidth={2}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Churn Rate by Contract Type</h2>
          <p className="text-xs text-slate-500 mb-4">Commitment duration vs attrition propensity</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.by_contract || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="category" tick={{ fontSize: 12, fill: '#64748B' }} />
                <YAxis unit="%" tick={{ fontSize: 12, fill: '#64748B' }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Legend />
                <Bar dataKey="churn_rate" name="Actual Churn %" fill="#DC2626" radius={[6, 6, 0, 0]} />
                <Bar dataKey="avg_predicted_prob" name="Predicted Prob %" fill="#2563EB" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Monthly Charges & Payment Method */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Churn by Monthly Charge Band</h2>
          <p className="text-xs text-slate-500 mb-4">Higher monthly pricing tiers carry heightened churn sensitivity</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.by_monthly_charges || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="category" tick={{ fontSize: 12, fill: '#64748B' }} />
                <YAxis unit="%" tick={{ fontSize: 12, fill: '#64748B' }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Bar dataKey="churn_rate" name="Churn Rate %" fill="#D97706" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Churn by Payment Method</h2>
          <p className="text-xs text-slate-500 mb-4">Manual electronic check shows elevated attrition vs auto-pay</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.by_payment_method || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis dataKey="category" type="category" width={145} tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Bar dataKey="churn_rate" name="Churn Rate %" fill="#0D9488" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Internet Service & Add-On Protection Impact */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Churn by Internet Service Type</h2>
          <p className="text-xs text-slate-500 mb-4">Fiber optic vs DSL vs No internet service</p>
          <div className="overflow-x-auto mt-2">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                <tr>
                  <th className="py-2.5 px-3">Internet Service</th>
                  <th className="py-2.5 px-3 text-right">Customers</th>
                  <th className="py-2.5 px-3 text-right">Churned</th>
                  <th className="py-2.5 px-3 text-right">Churn Rate</th>
                  <th className="py-2.5 px-3 text-right">Avg Bill (₹)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data?.by_internet_service || []).map((row) => (
                  <tr key={row.category} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-semibold text-slate-800">{row.category}</td>
                    <td className="py-2.5 px-3 text-right">{row.customers}</td>
                    <td className="py-2.5 px-3 text-right">{row.churned}</td>
                    <td className="py-2.5 px-3 text-right font-bold text-red-600">{row.churn_rate}%</td>
                    <td className="py-2.5 px-3 text-right">{formatINR(row.avg_monthly_charges)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Support & Security Add-on Impact</h2>
          <p className="text-xs text-slate-500 mb-4">Customers lacking OnlineSecurity or TechSupport churn significantly faster</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.by_service_addons || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis dataKey="category" type="category" width={175} tick={{ fontSize: 10, fill: '#475569' }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Bar dataKey="churn_rate" name="Churn Rate %" fill="#2563EB" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChurnAnalysis;
