import React, { useEffect, useState } from 'react';
import { CheckCircle2, Info, Megaphone, Plus, X } from 'lucide-react';
import {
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
import { useAuth } from '../hooks/useAuth';
import { CampaignEffectivenessData, CampaignItem } from '../types';
import { formatCompactINR, formatINR } from '../utils/formatters';

const STATUS_COLORS = ['#16A34A', '#2563EB', '#0D9488', '#D97706', '#DC2626', '#64748B'];

export const RetentionCampaigns: React.FC = () => {
  const { user, setLoginModalOpen } = useAuth();
  const [tab, setTab] = useState<'operations' | 'effectiveness'>('operations');
  const [campaigns, setCampaigns] = useState<CampaignItem[]>([]);
  const [effData, setEffData] = useState<CampaignEffectivenessData | null>(null);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [outcomeTarget, setOutcomeTarget] = useState<{ campaignId: string; customerId: string } | null>(null);

  const [newCamp, setNewCamp] = useState({
    name: '',
    description: '',
    target_risk_tier: 'High',
    offer_type: 'Contract Renewal Offer',
    status: 'Active',
    budget_inr: 50000,
  });

  const [outcomeForm, setOutcomeForm] = useState({
    retained: true,
    response_status: 'Retained',
    intervention_cost_inr: 150,
    notes: '',
  });

  const loadCampaigns = async () => {
    setLoading(true);
    try {
      const [list, eff] = await Promise.all([apiService.getCampaigns(), apiService.getCampaignEffectiveness()]);
      setCampaigns(list);
      setEffData(eff);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCampaigns();
  }, []);

  const handleCreateCampaign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      setLoginModalOpen(true);
      return;
    }
    await apiService.createCampaign(newCamp);
    setCreateOpen(false);
    setNewCamp({
      name: '',
      description: '',
      target_risk_tier: 'High',
      offer_type: 'Contract Renewal Offer',
      status: 'Active',
      budget_inr: 50000,
    });
    await loadCampaigns();
  };

  const handleStatusToggle = async (camp: CampaignItem, nextStatus: string) => {
    if (!user) {
      setLoginModalOpen(true);
      return;
    }
    await apiService.updateCampaign(camp.campaign_id, { status: nextStatus });
    await loadCampaigns();
  };

  const handleRecordOutcome = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!outcomeTarget) return;
    if (!user) {
      setLoginModalOpen(true);
      return;
    }
    await apiService.recordCampaignOutcome(outcomeTarget.campaignId, {
      customer_id: outcomeTarget.customerId,
      ...outcomeForm,
    });
    setOutcomeTarget(null);
    await loadCampaigns();
  };

  const totalSaved = campaigns.reduce((acc, c) => acc + c.estimated_revenue_saved_inr, 0);
  const totalCost = campaigns.reduce((acc, c) => acc + c.intervention_cost_inr, 0);
  const totalRetained = campaigns.reduce((acc, c) => acc + c.retained_count, 0);
  const effKpis = effData?.kpis;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            Retention Campaigns & Effectiveness Analytics
          </h1>
          <p className="text-sm text-slate-500">
            Create targeted campaigns, assign high-risk customers, record outcomes, and benchmark funnel conversion & ROI (₹).
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="inline-flex rounded-lg bg-white border border-slate-200 p-1 shadow-2xs">
            <button
              onClick={() => setTab('operations')}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold ${
                tab === 'operations' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Campaign Operations
            </button>
            <button
              onClick={() => setTab('effectiveness')}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold ${
                tab === 'effectiveness' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Effectiveness Analytics
            </button>
          </div>
          <button
            onClick={() => (user ? setCreateOpen(true) : setLoginModalOpen(true))}
            className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-sm"
          >
            <Plus className="w-4 h-4" />
            New Campaign
          </button>
        </div>
      </div>

      {/* Important Playbook Note */}
      <div className="bg-blue-50 border border-blue-200 rounded-xl p-3.5 flex items-start gap-3 text-xs text-blue-900">
        <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
        <span>
          Suggested retention actions are decision-support recommendations—always record customer responses and outcomes to measure actual retention lift and ROI.
        </span>
      </div>

      {tab === 'operations' ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Active Campaigns</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">
                {campaigns.filter((c) => c.status === 'Active').length}
              </div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Customers Retained</div>
              <div className="text-2xl font-bold text-emerald-700 mt-1">{totalRetained}</div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Estimated Annual Revenue Saved</div>
              <div className="text-2xl font-bold text-blue-700 mt-1">{formatINR(totalSaved)}</div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Intervention Spend</div>
              <div className="text-2xl font-bold text-slate-800 mt-1">{formatINR(totalCost)}</div>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900 mb-3">Campaign Outcomes Comparison (₹ Saved vs Cost)</h2>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={campaigns}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#475569' }} />
                  <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                  <Tooltip formatter={(v: number) => formatINR(v)} />
                  <Legend />
                  <Bar dataKey="estimated_revenue_saved_inr" name="Revenue Saved (₹)" fill="#16A34A" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="intervention_cost_inr" name="Intervention Cost (₹)" fill="#D97706" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {loading ? (
            <div className="text-sm text-slate-500">Loading campaigns...</div>
          ) : (
            <div className="space-y-4">
              {campaigns.map((camp) => (
                <div key={camp.campaign_id} className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div>
                      <div className="flex items-center gap-2.5">
                        <Megaphone className="w-4 h-4 text-blue-600" />
                        <h3 className="text-base font-bold text-slate-900">{camp.name}</h3>
                        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-700">
                          {camp.status}
                        </span>
                        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-blue-50 text-blue-700">
                          Target: {camp.target_risk_tier}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 mt-1">{camp.description || camp.offer_type}</p>
                    </div>

                    <select
                      value={camp.status}
                      onChange={(e) => handleStatusToggle(camp, e.target.value)}
                      className="px-2.5 py-1.5 border border-slate-200 rounded-lg bg-slate-50 text-xs font-medium"
                    >
                      <option value="Active">Active</option>
                      <option value="Paused">Paused</option>
                      <option value="Completed">Completed</option>
                      <option value="Draft">Draft</option>
                    </select>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs bg-slate-50 p-3 rounded-lg border border-slate-200/70">
                    <div>
                      <span className="text-slate-500 block">Assigned</span>
                      <strong className="text-slate-900">{camp.assigned_count}</strong>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Outcomes Evaluated</span>
                      <strong className="text-slate-900">{camp.outcomes_recorded}</strong>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Retention Rate</span>
                      <strong className="text-emerald-700">{camp.retention_rate_pct}%</strong>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Cost Spent</span>
                      <strong className="text-slate-800">{formatINR(camp.intervention_cost_inr)}</strong>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Est. Revenue Saved</span>
                      <strong className="text-blue-700">{formatINR(camp.estimated_revenue_saved_inr)}</strong>
                    </div>
                  </div>

                  {camp.assigned_customers.length > 0 && (
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left">
                        <thead className="text-[11px] text-slate-500 uppercase border-b border-slate-200">
                          <tr>
                            <th className="py-2 px-2">Customer ID</th>
                            <th className="py-2 px-2">Contract</th>
                            <th className="py-2 px-2">Assigned Action</th>
                            <th className="py-2 px-2">Status</th>
                            <th className="py-2 px-2 text-right">Monthly Bill</th>
                            <th className="py-2 px-2 text-right">Log Outcome</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {camp.assigned_customers.slice(0, 8).map((ac) => (
                            <tr key={ac.assignment_id}>
                              <td className="py-2 px-2 font-semibold text-blue-700">{ac.customer_id}</td>
                              <td className="py-2 px-2 text-slate-600">{ac.contract_type}</td>
                              <td className="py-2 px-2 text-slate-700">{ac.assigned_action}</td>
                              <td className="py-2 px-2">
                                <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-medium">
                                  {ac.response_status}
                                </span>
                              </td>
                              <td className="py-2 px-2 text-right">{formatINR(ac.monthly_charges)}</td>
                              <td className="py-2 px-2 text-right">
                                <button
                                  onClick={() =>
                                    user
                                      ? setOutcomeTarget({ campaignId: camp.campaign_id, customerId: ac.customer_id })
                                      : setLoginModalOpen(true)
                                  }
                                  className="inline-flex items-center gap-1 px-2 py-1 rounded bg-emerald-50 text-emerald-700 hover:bg-emerald-100 font-semibold"
                                >
                                  <CheckCircle2 className="w-3 h-3" />
                                  Record Outcome
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <>
          {/* Effectiveness KPIs */}
          <div className="grid grid-cols-1 sm:grid-cols-5 gap-4">
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Portfolio Win Rate</div>
              <div className="text-2xl font-bold text-emerald-700 mt-1">{effKpis?.win_rate_pct ?? 0}%</div>
              <div className="text-[11px] text-slate-500">
                {effKpis?.retained_customers ?? 0} of {effKpis?.total_outcomes ?? 0} evaluated
              </div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Overall Campaign ROI</div>
              <div className="text-2xl font-bold text-blue-700 mt-1">{effKpis?.overall_roi_pct ?? 0}%</div>
              <div className="text-[11px] text-slate-500">Net gain over spend</div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Net Revenue Saved</div>
              <div className="text-2xl font-bold text-teal-700 mt-1">{formatCompactINR(effKpis?.net_gain_inr)}</div>
              <div className="text-[11px] text-slate-500">Gross: {formatCompactINR(effKpis?.total_revenue_saved_inr)}</div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Cost per Retained Save</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">{formatINR(effKpis?.cost_per_retained_inr)}</div>
              <div className="text-[11px] text-slate-500">Total spend: {formatINR(effKpis?.total_cost_inr)}</div>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
              <div className="text-xs text-slate-500">Assigned Customers</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">{effKpis?.total_assigned ?? 0}</div>
              <div className="text-[11px] text-slate-500">Across {campaigns.length} campaigns</div>
            </div>
          </div>

          {/* Retention Funnel & Response Breakdown */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Retention Conversion Funnel</h2>
              <p className="text-xs text-slate-500 mb-4">Progression from initial campaign assignment to verified saves</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={effData?.funnel || []} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis dataKey="stage" type="category" width={165} tick={{ fontSize: 11, fill: '#334155' }} />
                    <Tooltip />
                    <Bar dataKey="count" name="Customers" fill="#2563EB" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Response Status Distribution</h2>
              <p className="text-xs text-slate-500 mb-4">Customer interaction outcomes across all assigned interventions</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={effData?.by_response_status || []}
                      dataKey="count"
                      nameKey="status"
                      innerRadius={45}
                      outerRadius={80}
                    >
                      {(effData?.by_response_status || []).map((_, i) => (
                        <Cell key={i} fill={STATUS_COLORS[i % STATUS_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Campaign ROI Scorecard Table & Risk Tier Comparison */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-8 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-3">Campaign Unit Economics & ROI Scorecard</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                    <tr>
                      <th className="py-2.5 px-3">Campaign</th>
                      <th className="py-2.5 px-3">Target</th>
                      <th className="py-2.5 px-3 text-right">Win Rate</th>
                      <th className="py-2.5 px-3 text-right">Cost (₹)</th>
                      <th className="py-2.5 px-3 text-right">Saved (₹)</th>
                      <th className="py-2.5 px-3 text-right">Net Gain (₹)</th>
                      <th className="py-2.5 px-3 text-right">ROI %</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(effData?.by_campaign || []).map((c) => (
                      <tr key={c.campaign_id} className="hover:bg-slate-50">
                        <td className="py-2.5 px-3 font-bold text-slate-900">
                          {c.name}
                          <div className="text-[11px] font-normal text-slate-500">{c.offer_type}</div>
                        </td>
                        <td className="py-2.5 px-3">{c.target_risk_tier}</td>
                        <td className="py-2.5 px-3 text-right font-semibold text-emerald-700">{c.retention_rate_pct}%</td>
                        <td className="py-2.5 px-3 text-right">{formatINR(c.intervention_cost_inr)}</td>
                        <td className="py-2.5 px-3 text-right font-semibold text-blue-700">
                          {formatINR(c.estimated_revenue_saved_inr)}
                        </td>
                        <td className="py-2.5 px-3 text-right font-bold text-teal-700">{formatINR(c.net_gain_inr)}</td>
                        <td className="py-2.5 px-3 text-right font-bold text-blue-700">{c.roi_pct}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="lg:col-span-4 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Effectiveness by Risk Tier</h2>
              <p className="text-xs text-slate-500 mb-3">Win rate & net savings across target tiers</p>
              <div className="space-y-3">
                {(effData?.by_risk_tier || []).map((rt) => (
                  <div key={rt.risk_tier} className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/70 text-xs">
                    <div className="flex items-center justify-between font-bold text-slate-900">
                      <span>{rt.risk_tier} Risk Tier</span>
                      <span className="text-emerald-700">{rt.win_rate_pct}% win rate</span>
                    </div>
                    <div className="mt-1.5 flex justify-between text-[11px] text-slate-600">
                      <span>{rt.retained} retained / {rt.outcomes} eval</span>
                      <span className="font-semibold text-blue-700">Net: {formatINR(rt.net_gain_inr)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}

      {/* Create Campaign Modal */}
      {createOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xl max-w-md w-full p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-900">Create Retention Campaign</h3>
              <button onClick={() => setCreateOpen(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreateCampaign} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Campaign Name</label>
                <input
                  type="text"
                  required
                  value={newCamp.name}
                  onChange={(e) => setNewCamp({ ...newCamp, name: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Offer / Intervention Type</label>
                <input
                  type="text"
                  required
                  value={newCamp.offer_type}
                  onChange={(e) => setNewCamp({ ...newCamp, offer_type: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Target Risk Tier</label>
                  <select
                    value={newCamp.target_risk_tier}
                    onChange={(e) => setNewCamp({ ...newCamp, target_risk_tier: e.target.value })}
                    className="w-full px-2.5 py-2 border border-slate-200 rounded-lg bg-white"
                  >
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                    <option value="All">All</option>
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Budget (₹)</label>
                  <input
                    type="number"
                    min={0}
                    value={newCamp.budget_inr}
                    onChange={(e) => setNewCamp({ ...newCamp, budget_inr: Number(e.target.value) })}
                    className="w-full px-2.5 py-2 border border-slate-200 rounded-lg"
                  />
                </div>
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Description</label>
                <textarea
                  rows={2}
                  value={newCamp.description}
                  onChange={(e) => setNewCamp({ ...newCamp, description: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                />
              </div>
              <button type="submit" className="w-full py-2.5 bg-blue-600 text-white rounded-lg font-semibold">
                Launch Campaign
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Record Outcome Modal */}
      {outcomeTarget && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xl max-w-md w-full p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-900">Record Outcome — {outcomeTarget.customerId}</h3>
              <button onClick={() => setOutcomeTarget(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleRecordOutcome} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Customer Response</label>
                <select
                  value={outcomeForm.response_status}
                  onChange={(e) =>
                    setOutcomeForm({
                      ...outcomeForm,
                      response_status: e.target.value,
                      retained: e.target.value === 'Retained' || e.target.value === 'Accepted Offer',
                    })
                  }
                  className="w-full px-2.5 py-2 border border-slate-200 rounded-lg bg-white"
                >
                  <option value="Retained">Retained</option>
                  <option value="Accepted Offer">Accepted Offer</option>
                  <option value="Contacted">Contacted</option>
                  <option value="Declined">Declined</option>
                  <option value="Churned">Churned</option>
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Intervention Cost (₹)</label>
                <input
                  type="number"
                  min={0}
                  value={outcomeForm.intervention_cost_inr}
                  onChange={(e) => setOutcomeForm({ ...outcomeForm, intervention_cost_inr: Number(e.target.value) })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Notes</label>
                <input
                  type="text"
                  value={outcomeForm.notes}
                  onChange={(e) => setOutcomeForm({ ...outcomeForm, notes: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                />
              </div>
              <button type="submit" className="w-full py-2.5 bg-emerald-600 text-white rounded-lg font-semibold">
                Save Retention Outcome
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default RetentionCampaigns;
