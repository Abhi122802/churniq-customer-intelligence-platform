import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { BrainCircuit, Search, UserCheck } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import apiService from '../services/api';
import { Customer360Data } from '../types';
import { formatINR, getRiskBadgeClasses } from '../utils/formatters';

export const Customer360: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [lookupId, setLookupId] = useState(id || '7590-VHVEG');
  const [data, setData] = useState<Customer360Data | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [scoring, setScoring] = useState(false);

  const loadCustomer = async (cid: string) => {
    setLoading(true);
    setError('');
    try {
      const res = await apiService.getCustomer360(cid);
      setData(res);
    } catch {
      setError(`Customer "${cid}" was not found.`);
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const targetId = id || '7590-VHVEG';
    setLookupId(targetId);
    loadCustomer(targetId);
  }, [id]);

  const handleLookup = (e: React.FormEvent) => {
    e.preventDefault();
    if (!lookupId.trim()) return;
    navigate(`/customers/${encodeURIComponent(lookupId.trim())}`);
  };

  const handleRescore = async () => {
    if (!data?.profile?.customer_id) return;
    setScoring(true);
    try {
      await apiService.predictSingle({ customer_id: data.profile.customer_id });
      await loadCustomer(data.profile.customer_id);
    } finally {
      setScoring(false);
    }
  };

  const profile = data?.profile;
  const latestPred = data?.latest_prediction;
  const services = data?.services || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Customer 360</h1>
          <p className="text-sm text-slate-500">
            Unified subscriber profile, subscribed services, billing summary, SHAP drivers, and prediction audit trail.
          </p>
        </div>

        <form onSubmit={handleLookup} className="flex items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={lookupId}
              onChange={(e) => setLookupId(e.target.value)}
              placeholder="Customer ID..."
              className="pl-9 pr-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
            />
          </div>
          <button type="submit" className="px-3.5 py-2 bg-blue-600 text-white rounded-lg text-xs font-semibold">
            Load Profile
          </button>
        </form>
      </div>

      {loading ? (
        <div className="text-sm text-slate-500 p-8">Loading Customer 360 intelligence...</div>
      ) : error || !profile ? (
        <div className="bg-red-50 border border-red-200 rounded-xl p-6 text-sm text-red-700 font-medium">
          {error || 'Customer profile unavailable.'}
        </div>
      ) : (
        <>
          {/* Summary Banner */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center">
                <UserCheck className="w-6 h-6" />
              </div>
              <div>
                <div className="flex items-center gap-2.5">
                  <h2 className="text-lg font-bold text-slate-900">{profile.customer_id}</h2>
                  <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${getRiskBadgeClasses(profile.risk_category)}`}>
                    {profile.risk_category} Risk ({(profile.churn_probability * 100).toFixed(1)}%)
                  </span>
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  {profile.segment_name} · {profile.contract_type} · {profile.tenure_months} months tenure · {profile.payment_method}
                </p>
              </div>
            </div>

            <button
              onClick={handleRescore}
              disabled={scoring}
              className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold"
            >
              <BrainCircuit className="w-4 h-4" />
              {scoring ? 'Re-scoring...' : 'Run Fresh ML Prediction'}
            </button>
          </div>

          {/* Metrics Row */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Monthly Charges</div>
              <div className="text-xl font-bold text-slate-900 mt-1">{formatINR(profile.monthly_charges)}</div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Monthly Revenue at Risk</div>
              <div className="text-xl font-bold text-red-600 mt-1">{formatINR(profile.monthly_revenue_at_risk)}</div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Total Billed to Date</div>
              <div className="text-xl font-bold text-slate-900 mt-1">{formatINR(profile.total_charges)}</div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Suggested Retention Focus</div>
              <div className="text-sm font-bold text-teal-700 mt-1">{profile.suggested_focus || 'Standard Care'}</div>
              <div className="text-[11px] text-slate-500">{profile.suggested_action}</div>
            </div>
          </div>

          {/* Next Best Action Card */}
          {data?.next_best_action && (
            <div className="bg-white border border-blue-200 rounded-xl p-5 shadow-2xs space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-[11px] font-bold text-blue-700 uppercase tracking-wider">
                    Next Best Action Engine · {data.next_best_action.situation_label}
                  </div>
                  <h3 className="text-base font-bold text-slate-900 mt-0.5">
                    {data.next_best_action.action_title} ({data.next_best_action.channel})
                  </h3>
                </div>
                <span className="px-3 py-1 rounded-full bg-blue-50 text-blue-800 border border-blue-200 text-xs font-bold">
                  {data.next_best_action.priority}
                </span>
              </div>
              <p className="text-xs text-slate-600">{data.next_best_action.rationale}</p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t border-slate-100 text-xs">
                <div>
                  <span className="text-slate-500 block">12M CLV ({data.next_best_action.clv_tier})</span>
                  <strong className="text-slate-900">{formatINR(data.next_best_action.clv_12m_inr)}</strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Campaign Cost</span>
                  <strong className="text-amber-700">{formatINR(data.next_best_action.estimated_cost_inr)}</strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Expected Net Gain</span>
                  <strong className="text-emerald-700">{formatINR(data.next_best_action.expected_net_value_inr)}</strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Expected ROI</span>
                  <strong className="text-blue-700">{data.next_best_action.expected_roi_pct}%</strong>
                </div>
              </div>
            </div>
          )}

          {/* SHAP Drivers + Services */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h3 className="text-sm font-bold text-slate-900 mb-1">Individual SHAP Churn Explanation</h3>
              <p className="text-xs text-slate-500 mb-4">Top features pushing churn probability up (red) or down (green)</p>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={latestPred?.shap_drivers || []} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis dataKey="label" type="category" width={165} tick={{ fontSize: 11, fill: '#334155' }} />
                    <Tooltip />
                    <Bar dataKey="shap_value" name="SHAP Contribution">
                      {(latestPred?.shap_drivers || []).map((d, idx) => (
                        <Cell key={idx} fill={d.shap_value >= 0 ? '#DC2626' : '#16A34A'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="lg:col-span-5 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h3 className="text-sm font-bold text-slate-900 mb-3">Subscribed Services ({services.service_count} Active)</h3>
              <div className="grid grid-cols-2 gap-2.5 text-xs">
                {[
                  ['Internet', services.internet_service],
                  ['Phone Service', services.phone_service],
                  ['Multiple Lines', services.multiple_lines],
                  ['Online Security', services.online_security],
                  ['Online Backup', services.online_backup],
                  ['Device Protection', services.device_protection],
                  ['Tech Support', services.tech_support],
                  ['Streaming TV', services.streaming_tv],
                  ['Streaming Movies', services.streaming_movies],
                ].map(([label, val]) => (
                  <div key={String(label)} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200/70">
                    <div className="text-[11px] text-slate-500">{label}</div>
                    <div className="font-semibold text-slate-800">{String(val || 'No')}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Prediction History & Campaign Assignments */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h3 className="text-sm font-bold text-slate-900 mb-3">Prediction History</h3>
              <div className="space-y-2 text-xs">
                {(data?.prediction_history || []).map((ph) => (
                  <div key={ph.prediction_id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50">
                    <div>
                      <span className={`px-2 py-0.5 rounded-full text-[11px] font-semibold mr-2 ${getRiskBadgeClasses(ph.risk_category)}`}>
                        {ph.risk_category}
                      </span>
                      <span className="font-bold text-slate-800">{(ph.churn_probability * 100).toFixed(1)}%</span>
                    </div>
                    <div className="text-slate-500">
                      {ph.model_version} · {new Date(ph.predicted_at).toLocaleString()}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h3 className="text-sm font-bold text-slate-900 mb-3">Retention Campaign Assignments</h3>
              {(data?.campaign_assignments || []).length === 0 ? (
                <p className="text-xs text-slate-500">No retention campaigns assigned to this customer yet.</p>
              ) : (
                <div className="space-y-2 text-xs">
                  {(data?.campaign_assignments || []).map((ca) => (
                    <div key={ca.assignment_id} className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                      <div className="flex items-center justify-between font-semibold text-slate-800">
                        <span>{ca.campaign_name}</span>
                        <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700">{ca.response_status}</span>
                      </div>
                      <div className="text-slate-500 mt-1">{ca.assigned_action}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default Customer360;
