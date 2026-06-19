import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import {
  trainXGBoostModel, getEPASummary, getEPAPredictions
} from '../api/telemetry';
import { StatCard } from '../components/ui/StatCard';
import { Badge } from '../components/ui/Badge';
import {
  Building2, Cpu, Brain, Activity, AlertTriangle,
  RefreshCw, ChevronDown, ChevronUp, Zap, CheckCircle, XCircle,
  BarChart3, ShieldAlert
} from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { CustomTooltip } from '../components/ui/Charts';

export default function EPADashboardPage({ onNavigate, showToast }) {
  const { authToken, user } = useAuth();
  const [epaData, setEpaData] = useState(null);
  const [allPredictions, setAllPredictions] = useState([]);
  const [selectedFacilityId, setSelectedFacilityId] = useState('');
  const [loading, setLoading] = useState(true);
  const [predictionsLoading, setPredictionsLoading] = useState(false);
  const [training, setTraining] = useState(false);
  const [expandedOrgs, setExpandedOrgs] = useState(false);

  const fetchAllData = useCallback(async () => {
    if (!authToken) return;
    setLoading(true);
    try {
      const [epaRes, predRes] = await Promise.all([
        getEPASummary(authToken),
        getEPAPredictions(authToken),
      ]);
      setEpaData(epaRes?.data || null);
      const predictions = predRes?.data || [];
      setAllPredictions(Array.isArray(predictions) ? predictions : []);
      // Auto-select first facility with data
      if (predictions.length > 0 && !selectedFacilityId) {
        setSelectedFacilityId(predictions[0].facility_id);
      }
    } catch (err) {
      console.error('EPA Dashboard fetch error:', err);
      showToast?.('Failed to load EPA data', 'error');
    } finally {
      setLoading(false);
    }
  }, [authToken, showToast]);

  useEffect(() => { fetchAllData(); }, [fetchAllData]);

  // Get selected facility prediction data
  const selectedPrediction = allPredictions.find(p => p.facility_id === selectedFacilityId) || null;
  const fuzzyPrediction = selectedPrediction?.fuzzy || null;
  const xgbPrediction = selectedPrediction?.xgboost || null;

  // Train XGBoost model
  const handleTrain = async () => {
    setTraining(true);
    try {
      const res = await trainXGBoostModel(authToken);
      showToast?.(res?.message || 'XGBoost model trained successfully!');
      await fetchAllData();
    } catch (err) {
      showToast?.(err.message || 'Training failed', 'error');
    } finally {
      setTraining(false);
    }
  };

  const stats = epaData || {};
  const xgbStatus = stats.xgboost || {};
  const fuzzyStatus = stats.fuzzy || {};
  const orgBreakdown = stats.org_breakdown || [];

  // Count facilities with available predictions
  const fuzzyCount = allPredictions.filter(p => p.fuzzy).length;
  const xgbCount = allPredictions.filter(p => p.xgboost).length;

  const renderPredictionSparkline = (prediction, label, color) => {
    if (!prediction) {
      return (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
          <div className="text-center py-8 text-slate-400">
            <Brain className={`w-10 h-10 mx-auto mb-2 ${label === 'XGBoost' ? 'text-cyan-300' : 'text-purple-300'}`} />
            <p className="font-semibold text-sm">{label === 'XGBoost' ? 'XGBoost Unavailable' : 'Fuzzy Unavailable'}</p>
            <p className="text-xs mt-1">
              {label === 'XGBoost'
                ? 'Model not trained. Click "Train XGBoost Model" above.'
                : 'scikit-fuzzy library not installed.'}
            </p>
          </div>
        </div>
      );
    }

    const chartData = (prediction.predicted_aqi || []).map((v, i) => ({
      hour: `T+${i}`,
      aqi: v,
    }));

    const peak = Math.max(...(prediction.predicted_aqi || [0]));

    return (
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
        <div className="flex items-center justify-between mb-3">
          <div>
            <h3 className="font-bold text-slate-800 text-sm flex items-center gap-2">
              <Brain className={`w-4 h-4 ${color === 'cyan' ? 'text-cyan-500' : 'text-purple-500'}`} />
              {label} AQI Forecast
            </h3>
            <p className="text-[10px] text-slate-400 mt-0.5">
              {selectedPrediction?.facility_name} &middot; {label === 'XGBoost' ? `R²=${xgbStatus.accuracy?.toFixed(4) || 'N/A'}` : 'Rule-based'}
            </p>
          </div>
          <span className={`text-[10px] px-2 py-1 rounded-full font-bold ${
            label === 'XGBoost' ? 'bg-cyan-100 text-cyan-700' : 'bg-purple-100 text-purple-700'
          }`}>
            {prediction.method || label.toLowerCase()}
          </span>
        </div>

        {/* Input mini-cards */}
        {selectedPrediction?.inputs && (
          <div className="grid grid-cols-4 gap-2 mb-3">
            {Object.entries(selectedPrediction.inputs).map(([key, val]) => (
              <div key={key} className="bg-slate-50 rounded-lg p-2">
                <p className="text-[9px] text-slate-400 uppercase font-bold">{key}</p>
                <p className="text-xs font-bold text-slate-700">{typeof val === 'number' ? val.toFixed(1) : val}</p>
              </div>
            ))}
          </div>
        )}

        {/* Sparkline */}
        <div className="h-20">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData}>
              <defs>
                <linearGradient id={`${color}Grad`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={color === 'cyan' ? '#06B6D4' : '#8B5CF6'} stopOpacity={0.3} />
                  <stop offset="95%" stopColor={color === 'cyan' ? '#06B6D4' : '#8B5CF6'} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="hour" tick={{ fontSize: 8, fill: '#94a3b8' }} interval={4} />
              <YAxis tick={{ fontSize: 8, fill: '#94a3b8' }} domain={[0, 500]} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="aqi" stroke={color === 'cyan' ? '#06B6D4' : '#8B5CF6'} fill={`url(#${color}Grad)`} strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Peak/Base badges */}
        <div className="flex items-center justify-between mt-2 pt-2 border-t border-slate-100">
          <div className="flex items-center gap-2">
            <span className={`text-[9px] px-2 py-0.5 rounded-full font-bold ${
              color === 'cyan' ? 'bg-cyan-100 text-cyan-700' : 'bg-purple-100 text-purple-700'
            }`}>
              Peak: {peak}
            </span>
            <span className="text-[9px] bg-emerald-100 text-emerald-600 px-2 py-0.5 rounded-full font-bold">
              Base: {prediction.base_sensor_aqi}
            </span>
          </div>
          {selectedPrediction?.sensor_timestamp && (
            <span className="text-[9px] text-slate-400">
              {new Date(selectedPrediction.sensor_timestamp).toLocaleString()}
            </span>
          )}
        </div>
      </div>
    );
  };

  const getAQIColor = (val) => {
    if (val <= 50) return 'text-emerald-600 bg-emerald-50';
    if (val <= 100) return 'text-yellow-600 bg-yellow-50';
    if (val <= 150) return 'text-orange-600 bg-orange-50';
    if (val <= 200) return 'text-red-600 bg-red-50';
    if (val <= 300) return 'text-purple-600 bg-purple-50';
    return 'text-rose-600 bg-rose-50';
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-cyan-600" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-800 flex items-center gap-2">
            <Building2 className="w-7 h-7 text-cyan-600" />
            EPA Authority Dashboard
          </h1>
          <p className="text-slate-500 mt-1">
            Cross-organization oversight &mdash; Compare Fuzzy Logic vs XGBoost AQI predictions
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={fetchAllData}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 rounded-xl hover:bg-slate-50 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>
      </div>

      {/* Cross-Org Summary Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3 sm:gap-5">
        <StatCard label="Organizations" value={stats.total_organizations || 0} icon={Building2} color="text-blue-600" bg="bg-blue-50" />
        <StatCard label="Facilities" value={stats.total_facilities || 0} icon={Cpu} color="text-emerald-600" bg="bg-emerald-50" />
        <StatCard label="Total Readings" value={stats.total_readings || 0} icon={Activity} color="text-violet-600" bg="bg-violet-50" />
        <StatCard label="Total Violations" value={stats.total_violations || 0} icon={AlertTriangle} color="text-red-600" bg="bg-red-50" />
        <StatCard label="Open Violations" value={stats.open_violations || 0} icon={AlertTriangle} color="text-amber-600" bg="bg-amber-50" />
      </div>

      {/* Model Status + Train Button */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div className="flex items-center gap-6">
            {/* XGBoost Status */}
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${xgbStatus.status === 'trained' ? 'bg-emerald-100' : 'bg-slate-100'}`}>
                {xgbStatus.status === 'trained'
                  ? <CheckCircle className="w-5 h-5 text-emerald-600" />
                  : <XCircle className="w-5 h-5 text-slate-400" />
                }
              </div>
              <div>
                <p className="text-xs font-bold text-slate-500 uppercase">XGBoost Model</p>
                <p className="text-sm font-bold text-slate-800">
                  {xgbStatus.status === 'trained' ? `Trained (${xgbCount}/${allPredictions.length} facilities)` : 'Not Trained'}
                </p>
                {xgbStatus.status === 'trained' && xgbStatus.accuracy && (
                  <p className="text-[10px] text-slate-400">
                    R²: {xgbStatus.accuracy.toFixed(4)} &middot; {xgbStatus.model_count} model(s)
                  </p>
                )}
              </div>
            </div>

            <div className="w-px h-12 bg-slate-200" />

            {/* Fuzzy Status */}
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${fuzzyStatus.available && fuzzyStatus.has_rules ? 'bg-purple-100' : 'bg-slate-100'}`}>
                {fuzzyStatus.available && fuzzyStatus.has_rules
                  ? <Brain className="w-5 h-5 text-purple-600" />
                  : <XCircle className="w-5 h-5 text-slate-400" />
                }
              </div>
              <div>
                <p className="text-xs font-bold text-slate-500 uppercase">Fuzzy Logic</p>
                <p className="text-sm font-bold text-slate-800">
                  {fuzzyStatus.available ? `Available (${fuzzyCount}/${allPredictions.length} facilities)` : 'Not Available'}
                </p>
                {fuzzyStatus.has_rules && (
                  <p className="text-[10px] text-slate-400">{fuzzyStatus.rule_count || 0} rules</p>
                )}
              </div>
            </div>
          </div>

          {/* Train Button */}
          <button
            onClick={handleTrain}
            disabled={training}
            className="flex items-center gap-2 px-6 py-3 bg-cyan-600 text-white rounded-xl hover:bg-cyan-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-bold text-sm"
          >
            {training ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                Training...
              </>
            ) : (
              <>
                <Zap className="w-4 h-4" />
                Train XGBoost Model
              </>
            )}
          </button>
        </div>
      </div>

      {/* All Facilities Overview Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-slate-100">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-slate-700 flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-cyan-600" />
              All Facilities &mdash; Latest AQI Predictions
            </h2>
            <Badge text={`${allPredictions.length} facilities`} className="bg-slate-100 text-slate-600" />
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50/50">
                <th className="px-4 py-3 text-left text-[10px] font-bold text-slate-500 uppercase">Facility</th>
                <th className="px-4 py-3 text-left text-[10px] font-bold text-slate-500 uppercase">Sensor</th>
                <th className="px-4 py-3 text-center text-[10px] font-bold text-slate-500 uppercase">Fuzzy Peak</th>
                <th className="px-4 py-3 text-center text-[10px] font-bold text-slate-500 uppercase">XGBoost Peak</th>
                <th className="px-4 py-3 text-center text-[10px] font-bold text-slate-500 uppercase">Compare</th>
              </tr>
            </thead>
            <tbody>
              {allPredictions.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-sm text-slate-400">No facility data available</td>
                </tr>
              ) : (
                allPredictions.map((p, i) => {
                  const fuzzyPeak = p.fuzzy ? Math.max(...(p.fuzzy.predicted_aqi || [0])) : null;
                  const xgbPeak = p.xgboost ? Math.max(...(p.xgboost.predicted_aqi || [0])) : null;
                  return (
                    <tr
                      key={p.facility_id || i}
                      onClick={() => setSelectedFacilityId(p.facility_id)}
                      className={`border-b border-slate-50 hover:bg-slate-50 cursor-pointer transition-colors ${selectedFacilityId === p.facility_id ? 'bg-cyan-50/50' : ''}`}
                    >
                      <td className="px-4 py-3">
                        <p className="font-semibold text-sm text-slate-700">{p.facility_name}</p>
                        {p.organization_name && (
                          <p className="text-[10px] text-slate-400">{p.organization_name}</p>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <div className="grid grid-cols-2 gap-x-3 gap-y-0.5">
                          <span className="text-[10px] text-slate-500">PM2.5: <b>{p.inputs?.pm25?.toFixed(1)}</b></span>
                          <span className="text-[10px] text-slate-500">PM10: <b>{p.inputs?.pm10?.toFixed(1)}</b></span>
                          <span className="text-[10px] text-slate-500">CO: <b>{p.inputs?.co?.toFixed(1)}</b></span>
                          <span className="text-[10px] text-slate-500">NO₂: <b>{p.inputs?.no2?.toFixed(1)}</b></span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-center">
                        {fuzzyPeak !== null ? (
                          <span className={`text-xs font-bold px-2 py-1 rounded-lg ${getAQIColor(fuzzyPeak)}`}>
                            {fuzzyPeak}
                          </span>
                        ) : (
                          <span className="text-[10px] text-slate-300">N/A</span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-center">
                        {xgbPeak !== null ? (
                          <span className={`text-xs font-bold px-2 py-1 rounded-lg ${getAQIColor(xgbPeak)}`}>
                            {xgbPeak}
                          </span>
                        ) : (
                          <span className="text-[10px] text-slate-300">N/A</span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <button
                          onClick={(e) => { e.stopPropagation(); setSelectedFacilityId(p.facility_id); }}
                          className={`text-[10px] px-3 py-1.5 rounded-lg font-bold transition-colors ${selectedFacilityId === p.facility_id ? 'bg-cyan-100 text-cyan-700' : 'bg-slate-100 text-slate-500 hover:bg-slate-200'}`}
                        >
                          View
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Dual Prediction Widgets: Fuzzy vs XGBoost */}
      {selectedPrediction && (
        <div>
          <h2 className="text-base font-bold text-slate-700 mb-3 flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-cyan-600" />
            24-Hour AQI Forecast Comparison
            <span className="text-xs font-normal text-slate-400">
              &mdash; {selectedPrediction.facility_name}
            </span>
          </h2>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {renderPredictionSparkline(fuzzyPrediction, 'Fuzzy Logic', 'purple')}
            {renderPredictionSparkline(xgbPrediction, 'XGBoost', 'cyan')}
          </div>
        </div>
      )}

      {/* Organization Breakdown */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <button
          onClick={() => setExpandedOrgs(!expandedOrgs)}
          className="w-full p-5 flex items-center justify-between hover:bg-slate-50 transition-colors"
        >
          <div className="flex items-center gap-2">
            <Building2 className="w-5 h-5 text-slate-500" />
            <span className="font-bold text-slate-700">Organization Breakdown</span>
            <Badge text={`${orgBreakdown.length} orgs`} className="bg-slate-100 text-slate-600" />
          </div>
          {expandedOrgs ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
        </button>

        {expandedOrgs && (
          <div className="px-5 pb-5 overflow-x-auto">
            {orgBreakdown.length === 0 ? (
              <p className="text-sm text-slate-400 text-center py-4">No organization data available</p>
            ) : (
              <table className="w-full">
                <thead>
                  <tr className="border-b border-slate-100">
                    <th className="px-3 py-2 text-left text-[10px] font-bold text-slate-500 uppercase">Organization</th>
                    <th className="px-3 py-2 text-left text-[10px] font-bold text-slate-500 uppercase">Facilities</th>
                    <th className="px-3 py-2 text-left text-[10px] font-bold text-slate-500 uppercase">Readings</th>
                    <th className="px-3 py-2 text-left text-[10px] font-bold text-slate-500 uppercase">Org ID</th>
                  </tr>
                </thead>
                <tbody>
                  {orgBreakdown.map((org, i) => (
                    <tr key={org.org_id || i} className="border-b border-slate-50 hover:bg-slate-50">
                      <td className="px-3 py-3 font-semibold text-sm text-slate-700">{org.org_name}</td>
                      <td className="px-3 py-3">
                        <Badge text={String(org.facilities)} className="bg-blue-100 text-blue-700" />
                      </td>
                      <td className="px-3 py-3 text-sm text-slate-600">{org.readings?.toLocaleString() || 0}</td>
                      <td className="px-3 py-3">
                        <span className="text-[10px] font-mono text-slate-400">{org.org_id}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="bg-gradient-to-br from-slate-800 to-slate-900 rounded-2xl p-6 text-white">
        <h3 className="font-bold text-lg mb-4">Quick Actions</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <button onClick={() => onNavigate?.('fuzzy-config')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
            <Brain className="w-6 h-6 mx-auto mb-2 text-purple-400" />
            <p className="text-xs font-bold">Fuzzy Config</p>
          </button>
          <button onClick={() => onNavigate?.('enforcement')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
            <AlertTriangle className="w-6 h-6 mx-auto mb-2 text-amber-400" />
            <p className="text-xs font-bold">Enforcement</p>
          </button>
          <button onClick={() => onNavigate?.('violations')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
            <ShieldAlert className="w-6 h-6 mx-auto mb-2 text-red-400" />
            <p className="text-xs font-bold">Violations</p>
          </button>
          {/* <button onClick={() => onNavigate?.('historical')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
            <BarChart3 className="w-6 h-6 mx-auto mb-2 text-blue-400" />
            <p className="text-xs font-bold">Historical Data</p>
          </button> */}
        </div>
      </div>
    </div>
  );
}
