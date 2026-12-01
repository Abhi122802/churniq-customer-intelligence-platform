import React, { useEffect, useState } from 'react';
import { BrainCircuit, Sparkles } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import apiService from '../services/api';
import { PredictionHistoryItem, PredictionResult } from '../types';
import { formatINR, getRiskBadgeClasses } from '../utils/formatters';

export const MLPredictions: React.FC = () => {
  const [form, setForm] = useState({
    customer_id: '',
    gender: 'Female',
    SeniorCitizen: 0,
    Partner: 'No',
    Dependents: 'No',
    tenure: 4,
    PhoneService: 'Yes',
    MultipleLines: 'No',
    InternetService: 'Fiber optic',
    OnlineSecurity: 'No',
    OnlineBackup: 'No',
    DeviceProtection: 'No',
    TechSupport: 'No',
    StreamingTV: 'Yes',
    StreamingMovies: 'Yes',
    Contract: 'Month-to-month',
    PaperlessBilling: 'Yes',
    PaymentMethod: 'Electronic check',
    MonthlyCharges: 89.5,
    TotalCharges: 358.0,
  });

  const [prediction, setPrediction] = useState<PredictionResult | null>(null);
  const [history, setHistory] = useState<PredictionHistoryItem[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const loadHistory = async () => {
    const res = await apiService.getPredictionsHistory({ page: 1, page_size: 10 });
    setHistory(res.items || []);
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const payload: Record<string, unknown> = { ...form };
      if (!form.customer_id.trim()) delete payload.customer_id;
      const res = await apiService.predictSingle(payload);
      setPrediction(res);
      await loadHistory();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">ML Predictions & SHAP Explainability</h1>
        <p className="text-sm text-slate-500">
          Score an existing Customer ID or simulate a subscriber profile to inspect calibrated probability and SHAP drivers.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Input Form */}
        <form onSubmit={handlePredict} className="lg:col-span-5 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
            <BrainCircuit className="w-4 h-4 text-blue-600" />
            <h2 className="text-sm font-bold text-slate-900">Customer Feature Input</h2>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="col-span-2">
              <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                Existing Customer ID (Optional — persists to history)
              </label>
              <input
                type="text"
                value={form.customer_id}
                onChange={(e) => setForm({ ...form, customer_id: e.target.value })}
                placeholder="e.g. 7590-VHVEG or leave blank for simulation"
                className="w-full px-3 py-1.5 border border-slate-200 rounded-lg text-xs"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 mb-1">Contract Type</label>
              <select
                value={form.Contract}
                onChange={(e) => setForm({ ...form, Contract: e.target.value })}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-xs bg-white"
              >
                <option value="Month-to-month">Month-to-month</option>
                <option value="One year">One year</option>
                <option value="Two year">Two year</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 mb-1">Internet Service</label>
              <select
                value={form.InternetService}
                onChange={(e) => setForm({ ...form, InternetService: e.target.value })}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-xs bg-white"
              >
                <option value="Fiber optic">Fiber optic</option>
                <option value="DSL">DSL</option>
                <option value="No">No</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 mb-1">Tenure (Months)</label>
              <input
                type="number"
                min={0}
                max={120}
                value={form.tenure}
                onChange={(e) => {
                  const t = Number(e.target.value);
                  setForm({ ...form, tenure: t, TotalCharges: Number((t * form.MonthlyCharges).toFixed(2)) });
                }}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-xs"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 mb-1">Monthly Charges (₹)</label>
              <input
                type="number"
                step="0.5"
                min={10}
                max={5000}
                value={form.MonthlyCharges}
                onChange={(e) => {
                  const mc = Number(e.target.value);
                  setForm({ ...form, MonthlyCharges: mc, TotalCharges: Number((form.tenure * mc).toFixed(2)) });
                }}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-xs"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 mb-1">Payment Method</label>
              <select
                value={form.PaymentMethod}
                onChange={(e) => setForm({ ...form, PaymentMethod: e.target.value })}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-xs bg-white"
              >
                <option value="Electronic check">Electronic check</option>
                <option value="Mailed check">Mailed check</option>
                <option value="Bank transfer (automatic)">Bank transfer (automatic)</option>
                <option value="Credit card (automatic)">Credit card (automatic)</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 mb-1">Tech Support</label>
              <select
                value={form.TechSupport}
                onChange={(e) => setForm({ ...form, TechSupport: e.target.value })}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-xs bg-white"
              >
                <option value="No">No</option>
                <option value="Yes">Yes</option>
                <option value="No internet service">No internet service</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 mb-1">Online Security</label>
              <select
                value={form.OnlineSecurity}
                onChange={(e) => setForm({ ...form, OnlineSecurity: e.target.value })}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-xs bg-white"
              >
                <option value="No">No</option>
                <option value="Yes">Yes</option>
                <option value="No internet service">No internet service</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 mb-1">Paperless Billing</label>
              <select
                value={form.PaperlessBilling}
                onChange={(e) => setForm({ ...form, PaperlessBilling: e.target.value })}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-xs bg-white"
              >
                <option value="Yes">Yes</option>
                <option value="No">No</option>
              </select>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold flex items-center justify-center gap-2 shadow-sm"
          >
            <Sparkles className="w-4 h-4" />
            {submitting ? 'Scoring & Computing SHAP...' : 'Predict Churn Probability'}
          </button>
        </form>

        {/* Prediction & SHAP Result */}
        <div className="lg:col-span-7 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          {!prediction ? (
            <div className="h-full flex flex-col items-center justify-center text-center py-12">
              <BrainCircuit className="w-10 h-10 text-blue-500 mb-3" />
              <h3 className="text-sm font-bold text-slate-800">Run a Live ML + SHAP Prediction</h3>
              <p className="text-xs text-slate-500 max-w-md mt-1">
                Submit the customer profile on the left to inspect predicted churn probability, risk classification, calibration confidence, and SHAP feature attributions.
              </p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-100">
                <div>
                  <span className="text-[11px] font-medium text-slate-500">Customer</span>
                  <div className="text-base font-bold text-slate-900">{prediction.customer_id}</div>
                </div>
                <span className={`px-3 py-1 rounded-full text-xs font-bold ${getRiskBadgeClasses(prediction.risk_category)}`}>
                  {prediction.risk_category} Risk
                </span>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                  <div className="text-[11px] text-slate-500">Churn Probability</div>
                  <div className="text-xl font-bold text-slate-900">
                    {(prediction.churn_probability * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                  <div className="text-[11px] text-slate-500">Monthly Rev at Risk</div>
                  <div className="text-xl font-bold text-red-600">{formatINR(prediction.monthly_revenue_at_risk)}</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                  <div className="text-[11px] text-slate-500">Model Confidence</div>
                  <div className="text-xl font-bold text-blue-700">
                    {(prediction.confidence_score * 100).toFixed(0)}%
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                  <div className="text-[11px] text-slate-500">Retention Focus</div>
                  <div className="text-xs font-bold text-teal-700 mt-1">{prediction.suggested_retention_focus}</div>
                </div>
              </div>

              <div>
                <h3 className="text-xs font-bold text-slate-800 mb-2">
                  SHAP Feature Attribution (Red = Increases Risk, Green = Reduces Risk)
                </h3>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={prediction.shap_drivers} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                      <YAxis dataKey="label" type="category" width={165} tick={{ fontSize: 11, fill: '#334155' }} />
                      <Tooltip />
                      <Bar dataKey="shap_value" name="SHAP Impact">
                        {prediction.shap_drivers.map((d, idx) => (
                          <Cell key={idx} fill={d.shap_value >= 0 ? '#DC2626' : '#16A34A'} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500 pt-2 border-t border-slate-100">
                <span>
                  Model: <strong className="text-slate-700">{prediction.model_name}</strong> ({prediction.model_version})
                  {prediction.calibration_brier_score != null && ` · Brier Score: ${prediction.calibration_brier_score}`}
                </span>
                <span>Timestamp: {new Date(prediction.predicted_at).toLocaleString()}</span>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Recent Prediction History */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
        <h2 className="text-sm font-bold text-slate-900 mb-3">Recent Prediction History (Append-Only Audit Log)</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
              <tr>
                <th className="py-2.5 px-3">Customer ID</th>
                <th className="py-2.5 px-3">Risk</th>
                <th className="py-2.5 px-3 text-right">Probability</th>
                <th className="py-2.5 px-3 text-right">Rev at Risk (₹)</th>
                <th className="py-2.5 px-3">Suggested Focus</th>
                <th className="py-2.5 px-3">Model Version</th>
                <th className="py-2.5 px-3">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {history.map((h) => (
                <tr key={h.prediction_id} className="hover:bg-slate-50">
                  <td className="py-2.5 px-3 font-semibold text-blue-700">{h.customer_id}</td>
                  <td className="py-2.5 px-3">
                    <span className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${getRiskBadgeClasses(h.risk_category)}`}>
                      {h.risk_category}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-right font-semibold">{(h.churn_probability * 100).toFixed(1)}%</td>
                  <td className="py-2.5 px-3 text-right">{formatINR(h.monthly_revenue_at_risk)}</td>
                  <td className="py-2.5 px-3 text-slate-700">{h.suggested_focus}</td>
                  <td className="py-2.5 px-3 text-slate-500">{h.model_version}</td>
                  <td className="py-2.5 px-3 text-slate-500">{new Date(h.predicted_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default MLPredictions;
