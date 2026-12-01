import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ExternalLink, Megaphone, Search, Sparkles, X } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import apiService from '../services/api';
import { useAuth } from '../hooks/useAuth';
import { CampaignItem, NBAPortfolioResponse, NextBestActionItem } from '../types';
import { formatCompactINR, formatINR, formatNumber, getRiskBadgeClasses } from '../utils/formatters';

const PRIORITY_BADGES: Record<string, string> = {
  'P1 - Critical': 'bg-red-50 text-red-700 border border-red-200',
  'P2 - High': 'bg-amber-50 text-amber-700 border border-amber-200',
  'P3 - Retention & Upsell': 'bg-blue-50 text-blue-700 border border-blue-200',
  'P3 - Cost-Capped': 'bg-teal-50 text-teal-700 border border-teal-200',
  'P3 - Standard': 'bg-slate-100 text-slate-700 border border-slate-200',
  'P4 - Nurture': 'bg-emerald-50 text-emerald-700 border border-emerald-200',
};

export const NextBestAction: React.FC = () => {
  const { user, setLoginModalOpen } = useAuth();
  const [data, setData] = useState<NBAPortfolioResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const [actionCode, setActionCode] = useState('All');
  const [riskCategory, setRiskCategory] = useState('All');
  const [clvTier, setClvTier] = useState('All');
  const [maxCost, setMaxCost] = useState<number>(600);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);

  // What-If NBA Evaluator
  const [simInput, setSimInput] = useState({
    churn_probability: 0.82,
    monthly_charges: 95,
    total_charges: 2500,
    contract_type: 'Month-to-month',
    segment_name: 'High-Value At-Risk',
    top_driver_feature: 'MonthlyCharges',
    internet_service: 'Fiber optic',
    tech_support: 'No',
    online_security: 'No',
    cost_multiplier: 1.0,
  });
  const [simOutput, setSimOutput] = useState<NextBestActionItem | null>(null);

  // Campaign Assignment Modal
  const [campaigns, setCampaigns] = useState<CampaignItem[]>([]);
  const [assignTarget, setAssignTarget] = useState<NextBestActionItem | null>(null);
  const [selectedCampaignId, setSelectedCampaignId] = useState('');
  const [assignMsg, setAssignMsg] = useState('');

  useEffect(() => {
    apiService.getCampaigns().then((list) => {
      setCampaigns(list);
      if (list.length > 0) setSelectedCampaignId(list[0].campaign_id);
    });
  }, []);

  useEffect(() => {
    setLoading(true);
    apiService
      .getNBAPortfolio({
        action_code: actionCode !== 'All' ? actionCode : undefined,
        risk_category: riskCategory !== 'All' ? riskCategory : undefined,
        clv_tier: clvTier !== 'All' ? clvTier : undefined,
        max_campaign_cost_inr: maxCost < 600 ? maxCost : undefined,
        search: search || undefined,
        page,
        page_size: 15,
      })
      .then(setData)
      .finally(() => setLoading(false));
  }, [actionCode, riskCategory, clvTier, maxCost, search, page]);

  useEffect(() => {
    apiService.evaluateNBA(simInput).then(setSimOutput);
  }, [simInput]);

  const applyPreset = (preset: string) => {
    if (preset === 'high_clv_risk') {
      setSimInput({
        ...simInput,
        churn_probability: 0.84,
        monthly_charges: 98,
        total_charges: 3200,
        contract_type: 'Month-to-month',
        segment_name: 'High-Value At-Risk',
        top_driver_feature: 'Contract',
        tech_support: 'Yes',
        online_security: 'Yes',
      });
    } else if (preset === 'price_sensitive') {
      setSimInput({
        ...simInput,
        churn_probability: 0.76,
        monthly_charges: 105,
        total_charges: 1400,
        contract_type: 'Month-to-month',
        segment_name: 'High-Value At-Risk',
        top_driver_feature: 'MonthlyCharges',
        tech_support: 'Yes',
        online_security: 'Yes',
      });
    } else if (preset === 'service_issues') {
      setSimInput({
        ...simInput,
        churn_probability: 0.79,
        monthly_charges: 85,
        total_charges: 900,
        contract_type: 'Month-to-month',
        segment_name: 'Early-Tenure Growth',
        top_driver_feature: 'TechSupport',
        tech_support: 'No',
        online_security: 'No',
      });
    } else if (preset === 'low_risk_vip') {
      setSimInput({
        ...simInput,
        churn_probability: 0.14,
        monthly_charges: 95,
        total_charges: 4800,
        contract_type: 'Two year',
        segment_name: 'Loyal Champions',
        top_driver_feature: 'tenure',
        tech_support: 'Yes',
        online_security: 'Yes',
      });
    } else if (preset === 'high_risk_low_clv') {
      setSimInput({
        ...simInput,
        churn_probability: 0.75,
        monthly_charges: 25,
        total_charges: 100,
        contract_type: 'Month-to-month',
        segment_name: 'Budget Newcomers',
        top_driver_feature: 'Contract',
        internet_service: 'No',
        tech_support: 'No internet service',
        online_security: 'No internet service',
      });
    }
  };

  const handleAssignSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignTarget || !selectedCampaignId) return;
    try {
      await apiService.assignCustomersToCampaign(
        selectedCampaignId,
        [assignTarget.customer_id],
        `${assignTarget.action_title} (${assignTarget.channel})`
      );
      setAssignMsg(`Assigned ${assignTarget.customer_id} to campaign.`);
      setTimeout(() => {
        setAssignTarget(null);
        setAssignMsg('');
      }, 900);
    } catch {
      setAssignMsg('Requires Analyst or Admin role to assign actions.');
    }
  };

  const kpis = data?.kpis;
  const playbooks = data?.playbook_summary || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Next Best Action Engine</h1>
        <p className="text-sm text-slate-500">
          Combines Churn Probability, 12M CLV, top SHAP drivers, Contract Type, Segment, and Campaign Cost (₹) into prioritized retention playbooks.
        </p>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="text-xs text-slate-500">Evaluated Portfolio</div>
          <div className="text-2xl font-bold text-slate-900 mt-1">{formatNumber(kpis?.total_evaluated)}</div>
          <div className="text-[11px] text-slate-500">{formatNumber(kpis?.p1_critical_count)} P1 Critical actions</div>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="text-xs text-slate-500">Projected Gross Saved</div>
          <div className="text-2xl font-bold text-blue-700 mt-1">{formatCompactINR(kpis?.total_expected_gross_saved_inr)}</div>
          <div className="text-[11px] text-slate-500">12M retention impact</div>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="text-xs text-slate-500">Required Campaign Cost</div>
          <div className="text-2xl font-bold text-amber-700 mt-1">{formatCompactINR(kpis?.total_campaign_cost_inr)}</div>
          <div className="text-[11px] text-slate-500">Outreach + offer cost</div>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="text-xs text-slate-500">Expected Net Value</div>
          <div className="text-2xl font-bold text-emerald-700 mt-1">{formatCompactINR(kpis?.total_expected_net_value_inr)}</div>
          <div className="text-[11px] text-slate-500">Post-cost retention surplus</div>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs">
          <div className="text-xs text-slate-500">Portfolio NBA ROI</div>
          <div className="text-2xl font-bold text-teal-700 mt-1">{kpis?.portfolio_roi_pct ?? 0}%</div>
          <div className="text-[11px] text-slate-500">Cost-gated recommendations</div>
        </div>
      </div>

      {/* Playbook Breakdown Chart & What-If Evaluator */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Recommended Playbooks — Net Value & Volume</h2>
          <p className="text-xs text-slate-500 mb-4">Expected net ₹ saved across all 6-factor decision playbooks</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={playbooks} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis dataKey="action_title" type="category" width={165} tick={{ fontSize: 10, fill: '#334155' }} />
                <Tooltip formatter={(v: number) => formatINR(v)} />
                <Legend />
                <Bar dataKey="total_net_value_inr" name="Net Value (₹)" fill="#2563EB" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Interactive What-If Evaluator */}
        <div className="lg:col-span-6 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-blue-600" />
              <h2 className="text-sm font-bold text-slate-900">What-If Decision Evaluator</h2>
            </div>
            <div className="flex flex-wrap gap-1.5 text-[10px]">
              {[
                ['high_clv_risk', 'High Risk + High CLV'],
                ['price_sensitive', 'High Risk + Price'],
                ['service_issues', 'High Risk + Service'],
                ['low_risk_vip', 'Low Risk + High CLV'],
                ['high_risk_low_clv', 'High Risk + Low CLV'],
              ].map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => applyPreset(key)}
                  className="px-2 py-1 rounded bg-slate-100 hover:bg-blue-50 text-slate-700 hover:text-blue-700 font-semibold"
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">
                Churn Prob: <strong className="text-blue-700">{(simInput.churn_probability * 100).toFixed(0)}%</strong>
              </label>
              <input
                type="range"
                min={0.05}
                max={0.95}
                step={0.01}
                value={simInput.churn_probability}
                onChange={(e) => setSimInput({ ...simInput, churn_probability: Number(e.target.value) })}
                className="w-full accent-blue-600"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Monthly Bill (₹)</label>
              <input
                type="number"
                value={simInput.monthly_charges}
                onChange={(e) => setSimInput({ ...simInput, monthly_charges: Number(e.target.value) })}
                className="w-full px-2.5 py-1 border border-slate-200 rounded-lg"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Total Charges (₹)</label>
              <input
                type="number"
                value={simInput.total_charges}
                onChange={(e) => setSimInput({ ...simInput, total_charges: Number(e.target.value) })}
                className="w-full px-2.5 py-1 border border-slate-200 rounded-lg"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Top SHAP Driver</label>
              <select
                value={simInput.top_driver_feature}
                onChange={(e) => setSimInput({ ...simInput, top_driver_feature: e.target.value })}
                className="w-full px-2 py-1 border border-slate-200 rounded-lg bg-white"
              >
                <option value="Contract">Contract Type</option>
                <option value="MonthlyCharges">Monthly Charges (Price)</option>
                <option value="TechSupport">Tech Support (Service)</option>
                <option value="OnlineSecurity">Online Security (Service)</option>
                <option value="tenure">Customer Tenure</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Contract</label>
              <select
                value={simInput.contract_type}
                onChange={(e) => setSimInput({ ...simInput, contract_type: e.target.value })}
                className="w-full px-2 py-1 border border-slate-200 rounded-lg bg-white"
              >
                <option value="Month-to-month">Month-to-month</option>
                <option value="One year">One year</option>
                <option value="Two year">Two year</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Campaign Cost Scale</label>
              <input
                type="number"
                step={0.25}
                min={0.5}
                max={3}
                value={simInput.cost_multiplier}
                onChange={(e) => setSimInput({ ...simInput, cost_multiplier: Number(e.target.value) })}
                className="w-full px-2.5 py-1 border border-slate-200 rounded-lg"
              />
            </div>
          </div>

          {simOutput && (
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="text-[11px] font-semibold text-slate-500 uppercase">{simOutput.situation_label}</span>
                  <div className="text-base font-bold text-blue-700">{simOutput.action_title}</div>
                </div>
                <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${PRIORITY_BADGES[simOutput.priority] || ''}`}>
                  {simOutput.priority}
                </span>
              </div>
              <p className="text-slate-600 leading-relaxed">{simOutput.rationale}</p>
              <div className="grid grid-cols-3 gap-2 pt-2 border-t border-slate-200/70">
                <div>
                  <span className="text-slate-500 block">Cost</span>
                  <strong className="text-amber-700">{formatINR(simOutput.estimated_cost_inr)}</strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Expected Net Gain</span>
                  <strong className="text-emerald-700">{formatINR(simOutput.expected_net_value_inr)}</strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Expected ROI</span>
                  <strong className="text-blue-700">{simOutput.expected_roi_pct}%</strong>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Filters & Queue */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
            placeholder="Search Customer ID, situation, SHAP driver..."
            className="w-full pl-9 pr-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
          />
        </div>

        <select
          value={actionCode}
          onChange={(e) => {
            setPage(1);
            setActionCode(e.target.value);
          }}
          className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
        >
          <option value="All">All NBA Playbooks</option>
          {playbooks.map((p) => (
            <option key={p.action_code} value={p.action_code}>
              {p.action_title} ({p.customers})
            </option>
          ))}
        </select>

        <select
          value={riskCategory}
          onChange={(e) => {
            setPage(1);
            setRiskCategory(e.target.value);
          }}
          className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
        >
          <option value="All">All Risk Tiers</option>
          <option value="High">High Risk</option>
          <option value="Medium">Medium Risk</option>
          <option value="Low">Low Risk</option>
        </select>

        <select
          value={clvTier}
          onChange={(e) => {
            setPage(1);
            setClvTier(e.target.value);
          }}
          className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
        >
          <option value="All">All CLV Tiers</option>
          <option value="High CLV">High CLV</option>
          <option value="Mid CLV">Mid CLV</option>
          <option value="Low CLV">Low CLV</option>
        </select>

        <div className="flex items-center gap-2 text-xs text-slate-600">
          <span>Max Cost:</span>
          <input
            type="range"
            min={50}
            max={600}
            step={50}
            value={maxCost}
            onChange={(e) => {
              setPage(1);
              setMaxCost(Number(e.target.value));
            }}
            className="w-24 accent-blue-600"
          />
          <span className="font-semibold text-slate-900">{maxCost >= 600 ? 'No Cap' : `₹${maxCost}`}</span>
        </div>
      </div>

      {/* Portfolio NBA Action Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-2xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 uppercase text-[11px]">
              <tr>
                <th className="py-3 px-3">Customer & Segment</th>
                <th className="py-3 px-3">Churn & CLV</th>
                <th className="py-3 px-3">Top SHAP Driver</th>
                <th className="py-3 px-3">Situation & Next Best Action</th>
                <th className="py-3 px-3 text-right">Cost (₹)</th>
                <th className="py-3 px-3 text-right">Net Gain (₹)</th>
                <th className="py-3 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    Computing portfolio Next Best Actions...
                  </td>
                </tr>
              ) : (
                (data?.items || []).map((item) => (
                  <tr key={item.customer_id} className="hover:bg-slate-50/80">
                    <td className="py-3 px-3">
                      <Link to={`/customers/${encodeURIComponent(item.customer_id)}`} className="font-bold text-blue-700 hover:underline">
                        {item.customer_id}
                      </Link>
                      <div className="text-[11px] text-slate-500">
                        {item.segment_name} · {item.contract_type}
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <div className="flex items-center gap-1.5">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${getRiskBadgeClasses(item.risk_category)}`}>
                          {(item.churn_probability * 100).toFixed(0)}%
                        </span>
                        <span className="font-semibold text-slate-800">{item.clv_tier}</span>
                      </div>
                      <div className="text-[11px] text-slate-500 mt-0.5">12M CLV: {formatINR(item.clv_12m_inr, 0)}</div>
                    </td>
                    <td className="py-3 px-3 text-slate-700 max-w-[180px]">{item.top_shap_driver}</td>
                    <td className="py-3 px-3">
                      <div className="font-bold text-slate-900">{item.action_title}</div>
                      <div className="text-[11px] text-slate-500">{item.situation_label} · {item.channel}</div>
                    </td>
                    <td className="py-3 px-3 text-right font-semibold text-amber-700">{formatINR(item.estimated_cost_inr, 0)}</td>
                    <td className="py-3 px-3 text-right">
                      <div className="font-bold text-emerald-700">{formatINR(item.expected_net_value_inr, 0)}</div>
                      <div className="text-[10px] text-slate-500">{item.expected_roi_pct}% ROI</div>
                    </td>
                    <td className="py-3 px-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <Link
                          to={`/customers/${encodeURIComponent(item.customer_id)}`}
                          className="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:text-blue-700 hover:bg-blue-50"
                          title="Customer 360"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                        </Link>
                        <button
                          onClick={() => {
                            if (!user) {
                              setLoginModalOpen(true);
                              return;
                            }
                            setAssignTarget(item);
                          }}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-blue-600 text-white text-[11px] font-semibold hover:bg-blue-700"
                        >
                          <Megaphone className="w-3 h-3" />
                          Execute
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 flex items-center justify-between text-xs text-slate-600">
          <span>
            Page {page} · {formatNumber(data?.total)} matching customers
          </span>
          <div className="flex gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="px-3 py-1 rounded border border-slate-200 bg-white disabled:opacity-40"
            >
              Previous
            </button>
            <button
              disabled={page * 15 >= (data?.total ?? 0)}
              onClick={() => setPage((p) => p + 1)}
              className="px-3 py-1 rounded border border-slate-200 bg-white disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {/* Execute / Assign Modal */}
      {assignTarget && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xl max-w-md w-full p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-900">Execute Next Best Action — {assignTarget.customer_id}</h3>
              <button onClick={() => setAssignTarget(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-slate-600 mb-3">{assignTarget.rationale}</p>
            <form onSubmit={handleAssignSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Target Retention Campaign</label>
                <select
                  value={selectedCampaignId}
                  onChange={(e) => setSelectedCampaignId(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg bg-white"
                >
                  {campaigns.map((c) => (
                    <option key={c.campaign_id} value={c.campaign_id}>
                      {c.name} ({c.target_risk_tier})
                    </option>
                  ))}
                </select>
              </div>
              {assignMsg && <p className="text-emerald-700 font-medium">{assignMsg}</p>}
              <button type="submit" className="w-full py-2 bg-blue-600 text-white rounded-lg font-semibold">
                Assign "{assignTarget.action_title}"
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default NextBestAction;
