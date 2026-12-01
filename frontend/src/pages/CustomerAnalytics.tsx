import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import apiService from '../services/api';
import { CLVAnalysisData, SegmentsAnalyticsData } from '../types';
import { formatCompactINR, formatINR, formatNumber } from '../utils/formatters';

const SEGMENT_COLORS = ['#2563EB', '#0D9488', '#D97706', '#DC2626', '#6366F1'];

export const CustomerAnalytics: React.FC = () => {
  const [tab, setTab] = useState<'segmentation' | 'clv'>('segmentation');
  const [data, setData] = useState<SegmentsAnalyticsData | null>(null);
  const [clvData, setClvData] = useState<CLVAnalysisData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([apiService.getSegmentsAnalytics(), apiService.getCLVAnalysis()])
      .then(([segRes, clvRes]) => {
        setData(segRes);
        setClvData(clvRes);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-sm text-slate-500 p-8">Loading customer segmentation & CLV analytics...</div>;
  }

  const segMeta = data?.segmentation;
  const segments = segMeta?.segments || [];
  const clvKpis = clvData?.kpis;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            Customer Analytics & Lifetime Value
          </h1>
          <p className="text-sm text-slate-500">
            K-Means behavioral clustering (k={segMeta?.optimal_k}, Silhouette={segMeta?.best_silhouette_score}), retention cohorts, and churn-adjusted CLV analysis (₹).
          </p>
        </div>

        <div className="inline-flex rounded-lg bg-white border border-slate-200 p-1 shadow-2xs">
          <button
            onClick={() => setTab('segmentation')}
            className={`px-3.5 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              tab === 'segmentation' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Segmentation & Behavior
          </button>
          <button
            onClick={() => setTab('clv')}
            className={`px-3.5 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              tab === 'clv' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Customer Lifetime Value Analysis
          </button>
        </div>
      </div>

      {tab === 'segmentation' ? (
        <>
          {/* Segment Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {segments.map((seg, idx) => (
              <div key={seg.cluster_id} className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-slate-800">{seg.segment_name}</span>
                  <span
                    className="w-3 h-3 rounded-full"
                    style={{ backgroundColor: SEGMENT_COLORS[idx % SEGMENT_COLORS.length] }}
                  />
                </div>
                <div className="text-2xl font-bold text-slate-900">{formatNumber(seg.customer_count)}</div>
                <div className="text-xs text-slate-500 mb-3">{seg.share_pct}% of portfolio</div>
                <div className="space-y-1 text-xs border-t border-slate-100 pt-2.5">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Avg Tenure:</span>
                    <span className="font-semibold text-slate-800">{seg.avg_tenure_months}m</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Avg Monthly Bill:</span>
                    <span className="font-semibold text-slate-800">{formatINR(seg.avg_monthly_charges)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Churn Rate:</span>
                    <span className="font-semibold text-red-600">{(seg.churn_rate * 100).toFixed(1)}%</span>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Tenure Distribution + Monthly Charges */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Tenure Distribution & Retention Cohort Curve</h2>
              <p className="text-xs text-slate-500 mb-4">Retained vs churned subscriber volume and retention % by tenure</p>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={data?.tenure_distribution || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="bin" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis yAxisId="left" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis yAxisId="right" orientation="right" unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <Tooltip />
                    <Legend />
                    <Bar yAxisId="left" dataKey="retained" name="Retained" stackId="a" fill="#2563EB" />
                    <Bar yAxisId="left" dataKey="churned" name="Churned" stackId="a" fill="#DC2626" />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="retention_rate"
                      name="Retention %"
                      stroke="#0D9488"
                      strokeWidth={2.5}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Monthly Charges Analysis</h2>
              <p className="text-xs text-slate-500 mb-4">Customer volume and churn rate across monthly charge bands (₹)</p>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={data?.monthly_charges_distribution || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="band" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis yAxisId="left" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis yAxisId="right" orientation="right" unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <Tooltip />
                    <Legend />
                    <Bar yAxisId="left" dataKey="customers" name="Subscribers" fill="#0D9488" radius={[6, 6, 0, 0]} />
                    <Line yAxisId="right" type="monotone" dataKey="churn_rate" name="Churn Rate %" stroke="#DC2626" strokeWidth={2.5} />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* CLV Estimates + Contract Distribution + Payment Behavior */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Estimated CLV by Segment</h2>
              <p className="text-xs text-slate-500 mb-4">Cumulative spend + expected 12M retention value (₹)</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data?.clv_estimates || []} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis dataKey="segment" type="category" width={120} tick={{ fontSize: 11, fill: '#475569' }} />
                    <Tooltip formatter={(v: number) => formatINR(v)} />
                    <Bar dataKey="avg_clv_inr" name="Avg CLV (₹)" fill="#2563EB" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Contract Distribution</h2>
              <p className="text-xs text-slate-500 mb-4">Subscription commitment mix across portfolio</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data?.contract_distribution || []}
                      dataKey="customers"
                      nameKey="contract_type"
                      innerRadius={45}
                      outerRadius={80}
                    >
                      {(data?.contract_distribution || []).map((_, i) => (
                        <Cell key={i} fill={SEGMENT_COLORS[i % SEGMENT_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(v: number) => formatNumber(v)} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Payment Behavior Analysis</h2>
              <p className="text-xs text-slate-500 mb-4">Auto-pay adoption, tenure, and churn propensity</p>
              <div className="space-y-3 mt-2">
                {(data?.payment_behavior || []).map((pm) => (
                  <div key={pm.payment_method} className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                    <div className="flex items-center justify-between text-xs font-semibold text-slate-800">
                      <span>{pm.payment_method}</span>
                      <span className={pm.auto_pay ? 'text-emerald-700' : 'text-amber-700'}>
                        {pm.auto_pay ? 'Auto-Pay' : 'Manual'}
                      </span>
                    </div>
                    <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
                      <span>{formatNumber(pm.customers)} users</span>
                      <span>Avg Tenure: {pm.avg_tenure}m</span>
                      <span className="font-semibold text-red-600">Churn: {pm.churn_rate}%</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      ) : (
        <>
          {/* CLV KPIs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Historical Realized Revenue</div>
              <div className="text-xl font-bold text-slate-900 mt-1">
                {formatCompactINR(clvKpis?.total_historical_revenue_inr)}
              </div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Expected 12M Forward CLV</div>
              <div className="text-xl font-bold text-blue-700 mt-1">
                {formatCompactINR(clvKpis?.total_expected_12m_forward_clv_inr)}
              </div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Expected 24M Forward CLV</div>
              <div className="text-xl font-bold text-teal-700 mt-1">
                {formatCompactINR(clvKpis?.total_expected_24m_forward_clv_inr)}
              </div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">12M CLV at Risk (Churn-Weighted)</div>
              <div className="text-xl font-bold text-red-600 mt-1">
                {formatCompactINR(clvKpis?.total_12m_clv_at_risk_inr)}
              </div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">High-Value & High-Risk VIPs</div>
              <div className="text-xl font-bold text-red-700 mt-1">
                {formatNumber(clvKpis?.high_value_high_risk_count)}
              </div>
              <div className="text-[11px] text-slate-500">
                Avg 12M CLV: {formatINR(clvKpis?.avg_customer_12m_clv_inr)}
              </div>
            </div>
          </div>

          {/* CLV Value Tiers & Contract CLV */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">CLV Value Tier Breakdown</h2>
              <p className="text-xs text-slate-500 mb-3">Percentile value tiers comparing retention & 12M exposure</p>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                    <tr>
                      <th className="py-2 px-3">CLV Tier</th>
                      <th className="py-2 px-3 text-right">Users</th>
                      <th className="py-2 px-3 text-right">Avg Tenure</th>
                      <th className="py-2 px-3 text-right">Avg 12M CLV</th>
                      <th className="py-2 px-3 text-right">12M At Risk</th>
                      <th className="py-2 px-3 text-right">Churn %</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(clvData?.clv_tiers || []).map((t) => (
                      <tr key={t.tier} className="hover:bg-slate-50">
                        <td className="py-2.5 px-3 font-bold text-slate-900">{t.tier}</td>
                        <td className="py-2.5 px-3 text-right">{formatNumber(t.customers)}</td>
                        <td className="py-2.5 px-3 text-right">{t.avg_tenure}m</td>
                        <td className="py-2.5 px-3 text-right font-semibold text-blue-700">{formatINR(t.avg_12m_clv)}</td>
                        <td className="py-2.5 px-3 text-right font-semibold text-red-600">
                          {formatCompactINR(t.clv_at_risk_12m)}
                        </td>
                        <td className="py-2.5 px-3 text-right">{t.churn_rate}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Historical vs Forward Churn-Adjusted CLV by Contract</h2>
              <p className="text-xs text-slate-500 mb-4">Comparing realized spend against 12M & 24M survival-adjusted CLV</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={clvData?.clv_by_contract || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="contract_type" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                    <Tooltip formatter={(v: number) => formatINR(v)} />
                    <Legend />
                    <Bar dataKey="avg_historical_clv" name="Historical Avg (₹)" fill="#64748B" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="avg_expected_12m_clv" name="Expected 12M CLV (₹)" fill="#2563EB" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="avg_expected_24m_clv" name="Expected 24M CLV (₹)" fill="#0D9488" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* 3x3 CLV Value vs Churn Risk Matrix */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900 mb-1">CLV Value × Churn Risk Action Matrix</h2>
            <p className="text-xs text-slate-500 mb-4">Prioritize retention capacity toward high-CLV high-risk cohorts</p>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {(clvData?.clv_risk_matrix || []).map((cell) => {
                const bg =
                  cell.risk_category === 'High'
                    ? 'bg-red-50/70 border-red-200'
                    : cell.risk_category === 'Medium'
                    ? 'bg-amber-50/70 border-amber-200'
                    : 'bg-emerald-50/70 border-emerald-200';
                return (
                  <div key={`${cell.value_tier}-${cell.risk_category}`} className={`p-4 rounded-xl border ${bg}`}>
                    <div className="flex items-center justify-between text-xs font-bold text-slate-900">
                      <span>{cell.value_tier}</span>
                      <span>{cell.risk_category} Risk</span>
                    </div>
                    <div className="mt-2 flex items-baseline justify-between">
                      <span className="text-xl font-bold text-slate-900">{formatNumber(cell.customers)}</span>
                      <span className="text-xs font-semibold text-red-700">
                        12M At Risk: {formatCompactINR(cell.clv_at_risk_12m_inr)}
                      </span>
                    </div>
                    <div className="mt-2 text-[11px] font-medium text-slate-700">{cell.strategy}</div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Top High-Value At-Risk VIPs */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900 mb-3">Top High-Value At-Risk Customers (Priority Save Queue)</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                  <tr>
                    <th className="py-2.5 px-3">Customer ID</th>
                    <th className="py-2.5 px-3">Segment</th>
                    <th className="py-2.5 px-3">Contract</th>
                    <th className="py-2.5 px-3 text-right">Monthly Bill</th>
                    <th className="py-2.5 px-3 text-right">12M CLV</th>
                    <th className="py-2.5 px-3 text-right">12M At Risk</th>
                    <th className="py-2.5 px-3 text-right">Churn Prob</th>
                    <th className="py-2.5 px-3">Suggested Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(clvData?.top_high_value_at_risk || []).map((v) => (
                    <tr key={v.customer_id} className="hover:bg-slate-50">
                      <td className="py-2.5 px-3 font-bold text-blue-700">
                        <Link to={`/customers/${encodeURIComponent(v.customer_id)}`} className="hover:underline">
                          {v.customer_id}
                        </Link>
                      </td>
                      <td className="py-2.5 px-3">{v.segment_name}</td>
                      <td className="py-2.5 px-3">{v.contract_type}</td>
                      <td className="py-2.5 px-3 text-right">{formatINR(v.monthly_charges)}</td>
                      <td className="py-2.5 px-3 text-right font-semibold text-blue-700">{formatINR(v.clv_12m_total)}</td>
                      <td className="py-2.5 px-3 text-right font-bold text-red-600">{formatINR(v.clv_at_risk_12m)}</td>
                      <td className="py-2.5 px-3 text-right font-semibold">{(v.churn_probability * 100).toFixed(1)}%</td>
                      <td className="py-2.5 px-3 text-slate-700">{v.suggested_action}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default CustomerAnalytics;
