import React, { useEffect, useState } from 'react';
import { AlertTriangle, Award, CheckCircle2, Sliders } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import apiService from '../services/api';
import {
  CategoricalDriftDetail,
  ModelComparisonEntry,
  ModelMetricsData,
  MonitoringData,
  NumericalDriftDetail,
  ThresholdAnalysisData,
} from '../types';

export const ModelPerformance: React.FC = () => {
  const [tab, setTab] = useState<'benchmark' | 'calibration' | 'monitoring'>('benchmark');
  const [data, setData] = useState<ModelMetricsData | null>(null);
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [loading, setLoading] = useState(true);

  // Calibration & Threshold Optimization interactive state
  const [thresholdParams, setThresholdParams] = useState({
    fn_cost_inr: 2000,
    fp_cost_inr: 250,
    retention_lift: 0.35,
    selected_threshold: 0.5,
  });
  const [thresholdResult, setThresholdResult] = useState<ThresholdAnalysisData | null>(null);

  // Advanced Monitoring interactive scenario state
  const [monitorScenario, setMonitorScenario] = useState('current_db');
  const [monitoringData, setMonitoringData] = useState<MonitoringData | null>(null);
  const [selectedDriftFeature, setSelectedDriftFeature] = useState('MonthlyCharges');

  useEffect(() => {
    apiService
      .getModelMetrics()
      .then((res) => {
        setData(res);
        setSelectedModel(res.champion_model || '');
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    apiService.getThresholdAndCalibration(thresholdParams).then(setThresholdResult);
  }, [thresholdParams]);

  useEffect(() => {
    apiService.getAdvancedMonitoring(monitorScenario).then(setMonitoringData);
  }, [monitorScenario]);

  if (loading) {
    return <div className="text-sm text-slate-500 p-8">Loading model evaluation, calibration & drift monitoring...</div>;
  }

  const models: ModelComparisonEntry[] = data?.model_comparisons || [];
  const activeModel = models.find((m) => m.model_name === selectedModel) || models[0];
  const cm = activeModel?.test?.confusion_matrix || { tn: 0, fp: 0, fn: 0, tp: 0 };

  const calSummary = thresholdResult?.calibration_comparison?.summary || data?.calibration_comparison?.summary || [];
  const calCurves = thresholdResult?.calibration_comparison?.curves || data?.calibration_comparison?.curves || {};
  const sweepData = thresholdResult?.threshold_sweep?.sweep || data?.threshold_sweep?.sweep || [];
  const liveCM = thresholdResult?.selected_metrics?.confusion_matrix || cm;
  const liveSelMetrics = thresholdResult?.selected_metrics;

  // Merge calibration curve bins into unified array for multi-line Reliability Diagram
  const rawPts = calCurves['Uncalibrated'] || [];
  const plattPts = calCurves['Platt Scaling (Sigmoid)'] || [];
  const isoPts = calCurves['Isotonic Regression'] || [];
  const reliabilityChartData = Array.from({ length: Math.max(rawPts.length, plattPts.length, isoPts.length) }, (_, idx) => ({
    bin: idx + 1,
    predicted_x: rawPts[idx]?.mean_predicted_prob ?? plattPts[idx]?.mean_predicted_prob ?? 0,
    uncalibrated: rawPts[idx]?.fraction_of_positives ?? null,
    platt: plattPts[idx]?.fraction_of_positives ?? null,
    isotonic: isoPts[idx]?.fraction_of_positives ?? null,
    perfect: rawPts[idx]?.mean_predicted_prob ?? plattPts[idx]?.mean_predicted_prob ?? 0,
  }));

  const numDriftDetails: NumericalDriftDetail[] = monitoringData?.numerical_drift?.feature_details || [];
  const catDriftDetails: CategoricalDriftDetail[] = monitoringData?.categorical_drift || [];
  const predDrift = monitoringData?.prediction_drift;
  const activeDriftObj = numDriftDetails.find((f) => f.feature === selectedDriftFeature) || numDriftDetails[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            Model Performance, Calibration & Monitoring
          </h1>
          <p className="text-sm text-slate-500">
            5-model evaluation, Platt/Isotonic calibration, cost-based threshold optimization, and multi-dimensional drift monitoring.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="inline-flex rounded-lg bg-white border border-slate-200 p-1 shadow-2xs">
            <button
              onClick={() => setTab('benchmark')}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold ${
                tab === 'benchmark' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Benchmark & SHAP
            </button>
            <button
              onClick={() => setTab('calibration')}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold ${
                tab === 'calibration' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Calibration & Thresholds
            </button>
            <button
              onClick={() => setTab('monitoring')}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold ${
                tab === 'monitoring' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Advanced Monitoring
            </button>
          </div>

          <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-emerald-50 border border-emerald-200 rounded-lg text-xs font-semibold text-emerald-800">
            <Award className="w-4 h-4 text-emerald-600" />
            {data?.champion_model} ({data?.model_version})
          </div>
        </div>
      </div>

      {tab === 'benchmark' && (
        <>
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900 mb-3">
              Held-Out Test Set Benchmark (n = {data?.splits?.test_rows})
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                  <tr>
                    <th className="py-2.5 px-3">Algorithm</th>
                    <th className="py-2.5 px-3 text-right">Accuracy</th>
                    <th className="py-2.5 px-3 text-right">Precision</th>
                    <th className="py-2.5 px-3 text-right">Recall</th>
                    <th className="py-2.5 px-3 text-right">F1-Score</th>
                    <th className="py-2.5 px-3 text-right">ROC-AUC (95% CI)</th>
                    <th className="py-2.5 px-3 text-right">PR-AUC</th>
                    <th className="py-2.5 px-3 text-right">Brier</th>
                    <th className="py-2.5 px-3 text-right">ECE</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {models.map((m) => {
                    const t = m.test;
                    const selected = m.model_name === activeModel?.model_name;
                    return (
                      <tr
                        key={m.model_name}
                        onClick={() => setSelectedModel(m.model_name)}
                        className={`cursor-pointer transition-colors ${selected ? 'bg-blue-50/70' : 'hover:bg-slate-50'}`}
                      >
                        <td className="py-2.5 px-3 font-bold text-slate-900">
                          {m.model_name}
                          {m.is_champion && (
                            <span className="ml-2 px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 text-[10px] font-bold">
                              Champion
                            </span>
                          )}
                        </td>
                        <td className="py-2.5 px-3 text-right">{(t.accuracy * 100).toFixed(1)}%</td>
                        <td className="py-2.5 px-3 text-right">{(t.precision * 100).toFixed(1)}%</td>
                        <td className="py-2.5 px-3 text-right">{(t.recall * 100).toFixed(1)}%</td>
                        <td className="py-2.5 px-3 text-right font-semibold">{(t.f1_score * 100).toFixed(1)}%</td>
                        <td className="py-2.5 px-3 text-right font-bold text-blue-700">
                          {t.roc_auc.toFixed(4)}
                          <span className="text-[10px] font-normal text-slate-400 block">
                            [{m.test_roc_auc_95ci?.[0]}–{m.test_roc_auc_95ci?.[1]}]
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-right font-semibold text-teal-700">{t.pr_auc.toFixed(4)}</td>
                        <td className="py-2.5 px-3 text-right">{t.brier_score.toFixed(4)}</td>
                        <td className="py-2.5 px-3 text-right">{t.ece ?? '—'}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Confusion Matrix — {activeModel?.model_name}</h2>
              <p className="text-xs text-slate-500 mb-4">Click any row above to inspect its held-out confusion matrix</p>
              <div className="grid grid-cols-2 gap-3 max-w-md mx-auto pt-2">
                <div className="p-5 rounded-xl bg-emerald-50 border border-emerald-200 text-center">
                  <div className="text-[11px] font-semibold text-emerald-700 uppercase">True Negative</div>
                  <div className="text-2xl font-bold text-emerald-900 mt-1">{cm.tn}</div>
                </div>
                <div className="p-5 rounded-xl bg-amber-50 border border-amber-200 text-center">
                  <div className="text-[11px] font-semibold text-amber-700 uppercase">False Positive</div>
                  <div className="text-2xl font-bold text-amber-900 mt-1">{cm.fp}</div>
                </div>
                <div className="p-5 rounded-xl bg-red-50 border border-red-200 text-center">
                  <div className="text-[11px] font-semibold text-red-700 uppercase">False Negative</div>
                  <div className="text-2xl font-bold text-red-900 mt-1">{cm.fn}</div>
                </div>
                <div className="p-5 rounded-xl bg-blue-50 border border-blue-200 text-center">
                  <div className="text-[11px] font-semibold text-blue-700 uppercase">True Positive</div>
                  <div className="text-2xl font-bold text-blue-900 mt-1">{cm.tp}</div>
                </div>
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Global SHAP Feature Importance</h2>
              <p className="text-xs text-slate-500 mb-4">Mean |SHAP| impact aggregated across test set predictions</p>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={(data?.global_feature_importance || []).slice(0, 10)} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis dataKey="label" type="category" width={165} tick={{ fontSize: 11, fill: '#334155' }} />
                    <Tooltip />
                    <Bar dataKey="mean_abs_shap" name="Mean |SHAP|" fill="#0D9488" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}

      {tab === 'calibration' && (
        <>
          {/* Probability Calibration Comparison */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-5 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs space-y-4">
              <div>
                <h2 className="text-sm font-bold text-slate-900">Post-Hoc Probability Calibration Benchmark</h2>
                <p className="text-xs text-slate-500">
                  Platt Scaling & Isotonic Regression fitted on validation split and evaluated on held-out test split.
                </p>
              </div>
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                  <tr>
                    <th className="py-2 px-2">Method</th>
                    <th className="py-2 px-2 text-right">Brier</th>
                    <th className="py-2 px-2 text-right">ECE</th>
                    <th className="py-2 px-2 text-right">Log Loss</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {calSummary.map((c) => (
                    <tr key={c.method} className="hover:bg-slate-50">
                      <td className="py-2.5 px-2 font-semibold text-slate-900">
                        {c.method}
                        {c.method === thresholdResult?.calibration_comparison?.recommended_calibrator && (
                          <span className="ml-1.5 px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 text-[10px] font-bold">
                            Best
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 px-2 text-right font-mono">{c.brier_score}</td>
                      <td className="py-2.5 px-2 text-right font-mono">{c.ece}</td>
                      <td className="py-2.5 px-2 text-right font-mono">{c.log_loss}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="lg:col-span-7 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Reliability Diagram (Calibration Curves)</h2>
              <p className="text-xs text-slate-500 mb-3">Comparing raw vs Platt-calibrated vs Isotonic-calibrated probabilities</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={reliabilityChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="predicted_x" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 11, fill: '#64748B' }} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="perfect" name="Ideal Diagonal" stroke="#94A3B8" strokeDasharray="4 4" dot={false} />
                    <Line type="monotone" dataKey="uncalibrated" name="Uncalibrated" stroke="#DC2626" strokeWidth={2} />
                    <Line type="monotone" dataKey="platt" name="Platt Scaling" stroke="#2563EB" strokeWidth={2.5} />
                    <Line type="monotone" dataKey="isotonic" name="Isotonic Regression" stroke="#0D9488" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Interactive Threshold Optimization */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <Sliders className="w-4 h-4 text-blue-600" />
                <div>
                  <h2 className="text-sm font-bold text-slate-900">Cost-Based Threshold Optimization</h2>
                  <p className="text-xs text-slate-500">
                    Adjust FN/FP costs (₹) and classification cutoff to balance recall, outreach volume, and net retention value
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap gap-2 text-[11px]">
                <span className="px-2.5 py-1 rounded bg-blue-50 text-blue-800 font-semibold">
                  Optimal F1 Cutoff: {thresholdResult?.threshold_sweep?.optimal_f1_threshold}
                </span>
                <span className="px-2.5 py-1 rounded bg-emerald-50 text-emerald-800 font-semibold">
                  Optimal Net Savings Cutoff: {thresholdResult?.threshold_sweep?.optimal_net_savings_threshold}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-600 mb-1">
                  Decision Threshold:{' '}
                  <span className="text-blue-700 font-bold">{thresholdParams.selected_threshold.toFixed(2)}</span>
                </label>
                <input
                  type="range"
                  min={0.1}
                  max={0.9}
                  step={0.05}
                  value={thresholdParams.selected_threshold}
                  onChange={(e) => setThresholdParams({ ...thresholdParams, selected_threshold: Number(e.target.value) })}
                  className="w-full accent-blue-600"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Missed Churner Cost (FN ₹)</label>
                <input
                  type="number"
                  min={100}
                  step={100}
                  value={thresholdParams.fn_cost_inr}
                  onChange={(e) => setThresholdParams({ ...thresholdParams, fn_cost_inr: Number(e.target.value) })}
                  className="w-full px-3 py-1.5 border border-slate-200 rounded-lg"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Outreach / Offer Cost (FP ₹)</label>
                <input
                  type="number"
                  min={10}
                  step={25}
                  value={thresholdParams.fp_cost_inr}
                  onChange={(e) => setThresholdParams({ ...thresholdParams, fp_cost_inr: Number(e.target.value) })}
                  className="w-full px-3 py-1.5 border border-slate-200 rounded-lg"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">
                  Expected Save Lift: <span className="font-bold">{(thresholdParams.retention_lift * 100).toFixed(0)}%</span>
                </label>
                <input
                  type="range"
                  min={0.1}
                  max={0.8}
                  step={0.05}
                  value={thresholdParams.retention_lift}
                  onChange={(e) => setThresholdParams({ ...thresholdParams, retention_lift: Number(e.target.value) })}
                  className="w-full accent-teal-600"
                />
              </div>
            </div>

            {/* Live Cutoff Metrics */}
            <div className="grid grid-cols-2 sm:grid-cols-6 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                <div className="text-slate-500">Precision</div>
                <div className="text-lg font-bold text-slate-900">{((liveSelMetrics?.precision ?? 0) * 100).toFixed(1)}%</div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                <div className="text-slate-500">Recall</div>
                <div className="text-lg font-bold text-slate-900">{((liveSelMetrics?.recall ?? 0) * 100).toFixed(1)}%</div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200/70">
                <div className="text-slate-500">F1-Score</div>
                <div className="text-lg font-bold text-blue-700">{((liveSelMetrics?.f1_score ?? 0) * 100).toFixed(1)}%</div>
              </div>
              <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200">
                <div className="text-emerald-700">TP / TN</div>
                <div className="text-lg font-bold text-emerald-900">
                  {liveCM.tp} / {liveCM.tn}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-red-50 border border-red-200">
                <div className="text-red-700">FP / FN</div>
                <div className="text-lg font-bold text-red-900">
                  {liveCM.fp} / {liveCM.fn}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-blue-50 border border-blue-200">
                <div className="text-blue-700">Flagged Rate</div>
                <div className="text-lg font-bold text-blue-900">
                  {(((liveCM.tp + liveCM.fp) / Math.max(1, liveCM.tp + liveCM.fp + liveCM.tn + liveCM.fn)) * 100).toFixed(1)}%
                </div>
              </div>
            </div>

            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={sweepData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="threshold" tick={{ fontSize: 11, fill: '#64748B' }} />
                  <YAxis yAxisId="left" tick={{ fontSize: 11, fill: '#64748B' }} />
                  <YAxis yAxisId="right" orientation="right" domain={[0, 1]} tick={{ fontSize: 11, fill: '#64748B' }} />
                  <Tooltip />
                  <Legend />
                  <ReferenceLine x={thresholdParams.selected_threshold} yAxisId="left" stroke="#1E293B" strokeDasharray="4 4" />
                  <Bar yAxisId="left" dataKey="net_savings_inr" name="Net Savings (₹)" fill="#16A34A" radius={[4, 4, 0, 0]} />
                  <Line yAxisId="right" type="monotone" dataKey="f1_score" name="F1-Score" stroke="#2563EB" strokeWidth={2.5} />
                  <Line yAxisId="right" type="monotone" dataKey="recall" name="Recall" stroke="#DC2626" strokeWidth={2} />
                  <Line yAxisId="right" type="monotone" dataKey="precision" name="Precision" stroke="#0D9488" strokeWidth={2} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}

      {tab === 'monitoring' && (
        <>
          {/* Scenario Selector & Alerts */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-2xs flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="text-xs font-bold text-slate-700">Monitoring Window / Scenario:</span>
              <select
                value={monitorScenario}
                onChange={(e) => setMonitorScenario(e.target.value)}
                className="px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium"
              >
                <option value="current_db">Live Production DB Portfolio</option>
                <option value="recent_0_6m">Recent Cohort (Tenure ≤ 6m)</option>
                <option value="fiber_optic">Fiber Optic Subpopulation</option>
                <option value="simulated_price_shift">Stress Test (+28% Price Hike Shift)</option>
              </select>
            </div>

            <div className="flex items-center gap-2 text-xs">
              {monitoringData?.overall_status === 'Healthy' ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-bold">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  System Healthy ({monitoringData?.sample_size} samples)
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-red-50 text-red-700 border border-red-200 font-bold">
                  <AlertTriangle className="w-3.5 h-3.5" />
                  {monitoringData?.overall_status} ({(monitoringData?.active_alerts || []).length} alerts)
                </span>
              )}
            </div>
          </div>

          {/* Numerical & Categorical Drift */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">Numerical Feature Drift (PSI, KS & Wasserstein)</h2>
              <p className="text-xs text-slate-500 mb-3">Click a feature row to inspect its distribution shift histogram</p>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                    <tr>
                      <th className="py-2 px-2">Feature</th>
                      <th className="py-2 px-2 text-right">Ref Mean</th>
                      <th className="py-2 px-2 text-right">Curr Mean</th>
                      <th className="py-2 px-2 text-right">PSI</th>
                      <th className="py-2 px-2 text-right">Wasserstein</th>
                      <th className="py-2 px-2 text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {numDriftDetails.map((fd) => (
                      <tr
                        key={fd.feature}
                        onClick={() => setSelectedDriftFeature(fd.feature)}
                        className={`cursor-pointer ${
                          activeDriftObj?.feature === fd.feature ? 'bg-blue-50/70' : 'hover:bg-slate-50'
                        }`}
                      >
                        <td className="py-2 px-2 font-semibold text-slate-800">{fd.feature}</td>
                        <td className="py-2 px-2 text-right">{fd.ref_mean}</td>
                        <td className="py-2 px-2 text-right">{fd.current_mean}</td>
                        <td className="py-2 px-2 text-right font-mono">{fd.psi}</td>
                        <td className="py-2 px-2 text-right font-mono">{fd.wasserstein_distance}</td>
                        <td className="py-2 px-2 text-right">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                              fd.drift_detected ? 'bg-red-50 text-red-700' : 'bg-emerald-50 text-emerald-700'
                            }`}
                          >
                            {fd.severity}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-1">
                Distribution Shift Overlay — {activeDriftObj?.feature || 'Feature'}
              </h2>
              <p className="text-xs text-slate-500 mb-3">Baseline training % vs current serving window %</p>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={activeDriftObj?.histogram || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="bin_label" tick={{ fontSize: 10, fill: '#64748B' }} />
                    <YAxis unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <Tooltip formatter={(v: number) => `${v}%`} />
                    <Legend />
                    <Bar dataKey="baseline_pct" name="Baseline %" fill="#64748B" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="current_pct" name="Current %" fill="#2563EB" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Categorical Drift & Prediction Score Drift */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900 mb-3">Categorical Feature Drift (Chi-Square & TVD)</h2>
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                  <tr>
                    <th className="py-2 px-2">Feature</th>
                    <th className="py-2 px-2 text-right">Chi² Stat</th>
                    <th className="py-2 px-2 text-right">p-value</th>
                    <th className="py-2 px-2 text-right">TVD</th>
                    <th className="py-2 px-2 text-right">PSI</th>
                    <th className="py-2 px-2 text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {catDriftDetails.map((cd) => (
                    <tr key={cd.feature}>
                      <td className="py-2 px-2 font-semibold text-slate-800">{cd.feature}</td>
                      <td className="py-2 px-2 text-right font-mono">{cd.chi2_statistic}</td>
                      <td className="py-2 px-2 text-right font-mono">{cd.p_value}</td>
                      <td className="py-2 px-2 text-right font-mono">{cd.tvd}</td>
                      <td className="py-2 px-2 text-right font-mono">{cd.psi}</td>
                      <td className="py-2 px-2 text-right">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            cd.drift_detected ? 'bg-red-50 text-red-700' : 'bg-emerald-50 text-emerald-700'
                          }`}
                        >
                          {cd.severity}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
              <div className="flex items-center justify-between mb-2">
                <h2 className="text-sm font-bold text-slate-900">Prediction Score & Risk Tier Shift</h2>
                <span className="text-xs font-mono text-slate-600">
                  Score PSI: <strong>{predDrift?.psi ?? 0}</strong> (Mean: {predDrift?.baseline_mean_prob ?? 0} →{' '}
                  {predDrift?.current_mean_prob ?? 0})
                </span>
              </div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={predDrift?.risk_tier_shift || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="tier" tick={{ fontSize: 12, fill: '#475569' }} />
                    <YAxis unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <Tooltip formatter={(v: number) => `${v}%`} />
                    <Legend />
                    <Bar dataKey="baseline_pct" name="Baseline Tier %" fill="#94A3B8" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="current_pct" name="Current Tier %" fill="#DC2626" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Slice-Based Error & Calibration Health */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900 mb-3">Subpopulation Slice Health (Held-Out Test Audit)</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                  <tr>
                    <th className="py-2 px-3">Dimension</th>
                    <th className="py-2 px-3">Slice</th>
                    <th className="py-2 px-3 text-right">Samples</th>
                    <th className="py-2 px-3 text-right">Actual Churn</th>
                    <th className="py-2 px-3 text-right">Pred Avg Prob</th>
                    <th className="py-2 px-3 text-right">F1-Score</th>
                    <th className="py-2 px-3 text-right">ROC-AUC</th>
                    <th className="py-2 px-3 text-right">Health</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(monitoringData?.slice_health || []).map((s, idx) => (
                    <tr key={idx} className="hover:bg-slate-50">
                      <td className="py-2 px-3 text-slate-500">{s.dimension}</td>
                      <td className="py-2 px-3 font-semibold text-slate-900">{s.slice}</td>
                      <td className="py-2 px-3 text-right">{s.samples}</td>
                      <td className="py-2 px-3 text-right">{s.actual_churn_pct}%</td>
                      <td className="py-2 px-3 text-right">{s.predicted_prob_pct}%</td>
                      <td className="py-2 px-3 text-right font-mono">{s.f1_score}</td>
                      <td className="py-2 px-3 text-right font-mono">{s.roc_auc ?? 'N/A'}</td>
                      <td className="py-2 px-3 text-right">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            s.health === 'Healthy' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'
                          }`}
                        >
                          {s.health}
                        </span>
                      </td>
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

export default ModelPerformance;
