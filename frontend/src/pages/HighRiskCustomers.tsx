import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, ExternalLink, Megaphone, Search, X } from 'lucide-react';
import apiService from '../services/api';
import { useAuth } from '../hooks/useAuth';
import { CampaignItem, CustomerListItem } from '../types';
import { formatINR, getRiskBadgeClasses } from '../utils/formatters';

export const HighRiskCustomers: React.FC = () => {
  const { user, setLoginModalOpen } = useAuth();
  const [customers, setCustomers] = useState<CustomerListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('High');
  const [sortBy, setSortBy] = useState('churn_probability');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  const [campaigns, setCampaigns] = useState<CampaignItem[]>([]);
  const [assignTarget, setAssignTarget] = useState<CustomerListItem | null>(null);
  const [selectedCampaignId, setSelectedCampaignId] = useState('');
  const [assignedAction, setAssignedAction] = useState('');
  const [assignMessage, setAssignMessage] = useState('');

  const loadCustomers = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiService.getCustomers({
        search: search || undefined,
        risk_category: riskFilter !== 'All' ? riskFilter : undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: 20,
      });
      setCustomers(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  }, [search, riskFilter, sortBy, sortOrder, page]);

  useEffect(() => {
    loadCustomers();
  }, [loadCustomers]);

  useEffect(() => {
    apiService.getCampaigns().then((list) => {
      setCampaigns(list);
      if (list.length > 0) setSelectedCampaignId(list[0].campaign_id);
    });
  }, []);

  const openAssignModal = (c: CustomerListItem) => {
    if (!user) {
      setLoginModalOpen(true);
      return;
    }
    setAssignTarget(c);
    setAssignedAction(c.suggested_action || 'Personal retention call & renewal offer');
    setAssignMessage('');
  };

  const handleAssignSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignTarget || !selectedCampaignId) return;
    try {
      await apiService.assignCustomersToCampaign(selectedCampaignId, [assignTarget.customer_id], assignedAction);
      setAssignMessage(`Assigned ${assignTarget.customer_id} to retention campaign.`);
      setTimeout(() => setAssignTarget(null), 900);
    } catch {
      setAssignMessage('Requires Analyst or Admin role to assign retention actions.');
    }
  };

  const exportUrl = apiService.getCustomerExportUrl({
    search: search || undefined,
    risk_category: riskFilter !== 'All' ? riskFilter : undefined,
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">High-Risk Customers</h1>
          <p className="text-sm text-slate-500">
            Search, filter, prioritize by probability or monthly revenue at risk (₹), inspect Customer 360, and assign retention actions.
          </p>
        </div>
        <a
          href={exportUrl}
          className="inline-flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50 shadow-2xs"
        >
          <Download className="w-4 h-4 text-blue-600" />
          Export CSV
        </a>
      </div>

      {/* Controls */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
            placeholder="Search by Customer ID, contract, payment method..."
            className="w-full pl-9 pr-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
          />
        </div>

        <select
          value={riskFilter}
          onChange={(e) => {
            setPage(1);
            setRiskFilter(e.target.value);
          }}
          className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700"
        >
          <option value="All">All Risk Tiers</option>
          <option value="High">High Risk (≥70%)</option>
          <option value="Medium">Medium Risk (31–69%)</option>
          <option value="Low">Low Risk (≤30%)</option>
        </select>

        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700"
        >
          <option value="churn_probability">Sort: Churn Probability</option>
          <option value="monthly_revenue_at_risk">Sort: Revenue at Risk (₹)</option>
          <option value="monthly_charges">Sort: Monthly Charges (₹)</option>
          <option value="tenure_months">Sort: Tenure</option>
        </select>

        <button
          onClick={() => setSortOrder((o) => (o === 'desc' ? 'asc' : 'desc'))}
          className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-semibold text-slate-700"
        >
          {sortOrder === 'desc' ? 'Descending ↓' : 'Ascending ↑'}
        </button>
      </div>

      {/* Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-2xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 uppercase text-[11px]">
              <tr>
                <th className="py-3 px-4">Customer</th>
                <th className="py-3 px-4">Risk</th>
                <th className="py-3 px-4">Probability</th>
                <th className="py-3 px-4 text-right">Monthly Charges</th>
                <th className="py-3 px-4 text-right">Rev at Risk</th>
                <th className="py-3 px-4">Contract / Tenure</th>
                <th className="py-3 px-4">Suggested Focus</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-slate-400">
                    Loading customers...
                  </td>
                </tr>
              ) : (
                customers.map((c) => (
                  <tr key={c.customer_id} className="hover:bg-slate-50/80">
                    <td className="py-3 px-4 font-bold text-slate-900">
                      <Link to={`/customers/${encodeURIComponent(c.customer_id)}`} className="text-blue-700 hover:underline">
                        {c.customer_id}
                      </Link>
                      <div className="text-[11px] font-normal text-slate-500">{c.segment_name}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold ${getRiskBadgeClasses(c.risk_category)}`}>
                        {c.risk_category}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-800 w-10">
                          {(c.churn_probability * 100).toFixed(0)}%
                        </span>
                        <div className="w-16 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                          <div
                            className={`h-full ${
                              c.risk_category === 'High'
                                ? 'bg-red-600'
                                : c.risk_category === 'Medium'
                                ? 'bg-amber-500'
                                : 'bg-emerald-500'
                            }`}
                            style={{ width: `${Math.min(100, c.churn_probability * 100)}%` }}
                          />
                        </div>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-right font-semibold text-slate-800">{formatINR(c.monthly_charges)}</td>
                    <td className="py-3 px-4 text-right font-semibold text-red-600">
                      {formatINR(c.monthly_revenue_at_risk)}
                    </td>
                    <td className="py-3 px-4">
                      <div className="text-slate-800 font-medium">{c.contract_type}</div>
                      <div className="text-[11px] text-slate-500">{c.tenure_months} months</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="inline-block px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-medium">
                        {c.suggested_focus || 'Review'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <Link
                          to={`/customers/${encodeURIComponent(c.customer_id)}`}
                          className="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:text-blue-700 hover:bg-blue-50"
                          title="Customer 360"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                        </Link>
                        <button
                          onClick={() => openAssignModal(c)}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-blue-600 text-white text-[11px] font-semibold hover:bg-blue-700"
                        >
                          <Megaphone className="w-3 h-3" />
                          Assign
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 flex items-center justify-between text-xs text-slate-600">
          <span>
            Showing page {page} ({total} matching customers)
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
              disabled={page * 20 >= total}
              onClick={() => setPage((p) => p + 1)}
              className="px-3 py-1 rounded border border-slate-200 bg-white disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {/* Assign Modal */}
      {assignTarget && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xl max-w-md w-full p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-900">
                Assign Retention Action — {assignTarget.customer_id}
              </h3>
              <button onClick={() => setAssignTarget(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleAssignSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Retention Campaign</label>
                <select
                  value={selectedCampaignId}
                  onChange={(e) => setSelectedCampaignId(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg bg-white"
                >
                  {campaigns.map((camp) => (
                    <option key={camp.campaign_id} value={camp.campaign_id}>
                      {camp.name} ({camp.target_risk_tier})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Intervention / Offer</label>
                <input
                  type="text"
                  required
                  value={assignedAction}
                  onChange={(e) => setAssignedAction(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                />
              </div>
              {assignMessage && <p className="text-emerald-700 font-medium">{assignMessage}</p>}
              <button type="submit" className="w-full py-2 bg-blue-600 text-white rounded-lg font-semibold">
                Confirm Assignment
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default HighRiskCustomers;
