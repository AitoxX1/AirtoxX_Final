import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiGet, apiPut } from '../api/client';
import { Save, RefreshCw, AlertTriangle, Gauge } from 'lucide-react';

const DEFAULT_THRESHOLDS = [
  { key: 'pm25', name: 'PM2.5',           unit: 'µg/m³', limit: 75.0,  averaging: '24-hour' },
  { key: 'pm10', name: 'PM10',            unit: 'µg/m³', limit: 150.0, averaging: '24-hour' },
  { key: 'co',   name: 'Carbon Monoxide',  unit: 'ppm',   limit: 10.0,  averaging: '8-hour'  },
  { key: 'no2',  name: 'Nitrogen Dioxide', unit: 'ppb',   limit: 80.0,  averaging: '1-hour'  },
  { key: 'so2',  name: 'Sulfur Dioxide',   unit: 'ppm',   limit: 2.5,   averaging: '1-hour'  },
  { key: 'o3',   name: 'Ozone',            unit: 'ppm',   limit: 0.2,   averaging: '1-hour'  },
  { key: 'voc',  name: 'VOC',              unit: 'ppb',   limit: 500.0, averaging: '1-hour'  },
];

const PEQSThresholds = () => {
  const { authToken } = useAuth();
  const [thresholds, setThresholds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState({ type: '', text: '' });
  const [lastUpdated, setLastUpdated] = useState(null);
  const [testValue, setTestValue] = useState('');
  const [testPollutant, setTestPollutant] = useState('pm25');
  const [testResult, setTestResult] = useState(null);

  useEffect(() => {
    fetchThresholds();
  }, []);

  const fetchThresholds = async () => {
    setLoading(true);
    try {
      const data = await apiGet('/api/enforcement/config/peqs-thresholds/', authToken);
      setThresholds(data.thresholds || []);
      setLastUpdated(data.updated_at || null);
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to load PEQS thresholds: ' + err.message });
    } finally {
      setLoading(false);
    }
  };

  const updateLimit = (index, value) => {
    const updated = [...thresholds];
    updated[index] = { ...updated[index], limit: parseFloat(value) || 0 };
    setThresholds(updated);
  };

  const resetToDefaults = () => {
    setThresholds(DEFAULT_THRESHOLDS.map(t => ({ ...t })));
    setMessage({ type: 'info', text: 'Reset to PEQS 2024 defaults. Click Save to apply.' });
  };

  const saveThresholds = async () => {
    setSaving(true);
    setMessage({ type: '', text: '' });

    // Validate
    for (let i = 0; i < thresholds.length; i++) {
      const t = thresholds[i];
      if (!t.key || !t.name || t.limit == null || t.limit <= 0) {
        setMessage({ type: 'error', text: `Row ${i + 1} (${t.key || 'unknown'}): limit must be a positive number.` });
        setSaving(false);
        return;
      }
    }

    try {
      const result = await apiPut('/api/enforcement/config/peqs-thresholds/update/', authToken, {
        thresholds: thresholds.map(t => ({
          key: t.key,
          name: t.name,
          unit: t.unit,
          limit: t.limit,
          averaging: t.averaging,
        }))
      });
      setMessage({ type: 'success', text: result.message || 'PEQS thresholds updated successfully!' });
      setLastUpdated(result.updated_at || null);
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to save: ' + err.message });
    } finally {
      setSaving(false);
    }
  };

  const runTest = () => {
    const value = parseFloat(testValue);
    if (isNaN(value) || value < 0) {
      setTestResult({ type: 'error', text: 'Enter a valid positive number.' });
      return;
    }
    const t = thresholds.find(th => th.key === testPollutant);
    if (!t) {
      setTestResult({ type: 'error', text: 'Selected pollutant not configured.' });
      return;
    }
    const exceeded = value > t.limit;
    const pctAbove = t.limit > 0 ? ((value - t.limit) / t.limit * 100).toFixed(1) : 0;
    setTestResult({
      type: exceeded ? 'violation' : 'compliant',
      text: exceeded
        ? `VIOLATION: ${value} ${t.unit} exceeds the ${t.limit} ${t.unit} limit by ${pctAbove}%. A fine would be triggered.`
        : `COMPLIANT: ${value} ${t.unit} is within the ${t.limit} ${t.unit} limit. No violation.`,
      exceeded,
      pctAbove,
    });
  };

  const getSeverityBadge = (limit) => {
    if (limit <= 1) return 'bg-red-100 text-red-800 border-red-200';
    if (limit <= 10) return 'bg-orange-100 text-orange-800 border-orange-200';
    if (limit <= 100) return 'bg-yellow-100 text-yellow-800 border-yellow-200';
    return 'bg-blue-100 text-blue-800 border-blue-200';
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-red-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-800 flex items-center gap-2">
            <Gauge className="w-7 h-7 text-red-600" />
            PEQS Compliance Thresholds
          </h1>
          <p className="text-slate-500 mt-1">
            Configure pollutant limits that trigger <strong>violations and fines</strong>. Applied system-wide to all sensors and organizations.
          </p>
          {lastUpdated && (
            <p className="text-xs text-slate-400 mt-1">
              Last updated: {new Date(lastUpdated).toLocaleString()}
            </p>
          )}
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={resetToDefaults}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 rounded-xl hover:bg-slate-50 transition-colors text-sm"
          >
            Reset to PEQS 2024
          </button>
          <button
            onClick={fetchThresholds}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 rounded-xl hover:bg-slate-50 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>
      </div>

      {/* Message */}
      {message.text && (
        <div className={`p-4 rounded-xl border ${
          message.type === 'success' ? 'bg-green-50 border-green-200 text-green-800' :
          message.type === 'error' ? 'bg-red-50 border-red-200 text-red-800' :
          'bg-blue-50 border-blue-200 text-blue-800'
        }`}>
          {message.text}
        </div>
      )}

      {/* Info Box */}
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex items-start gap-3">
        <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
        <div className="text-sm text-amber-800">
          <strong>Important:</strong> Changing thresholds affects <strong>all new sensor readings</strong> immediately. 
          Lowering a limit may retroactively flag existing readings as non-compliant on the next detector cycle (every 5 minutes).
          The automated violation detector uses these thresholds to create fine tickets.
        </div>
      </div>

      {/* Thresholds Table */}
      <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
        <div className="p-6 border-b border-slate-100 bg-slate-50">
          <h2 className="font-bold text-slate-700">Pollutant Limits ({thresholds.length} pollutants)</h2>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50/50">
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Pollutant</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Unit</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Averaging Period</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Limit (Threshold)</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Key</th>
              </tr>
            </thead>
            <tbody>
              {thresholds.map((t, index) => (
                <tr key={t.key} className={`border-b border-slate-50 ${index % 2 === 0 ? 'bg-white' : 'bg-slate-50/30'}`}>
                  <td className="px-4 py-3 font-semibold text-slate-800">{t.name}</td>
                  <td className="px-4 py-3 text-slate-600">{t.unit}</td>
                  <td className="px-4 py-3 text-slate-600">{t.averaging || '—'}</td>
                  <td className="px-4 py-3">
                    <input
                      type="number"
                      value={t.limit}
                      onChange={(e) => updateLimit(index, e.target.value)}
                      step={t.limit < 10 ? '0.1' : '1'}
                      min="0"
                      className="w-28 px-3 py-2 border border-slate-200 rounded-lg text-sm font-mono focus:ring-2 focus:ring-red-500 focus:border-red-500"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-1 rounded text-xs font-mono font-bold border ${getSeverityBadge(t.limit)}`}>
                      {t.key}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Save Button */}
        <div className="p-6 border-t border-slate-200 flex justify-end">
          <button
            onClick={saveThresholds}
            disabled={saving}
            className="flex items-center gap-2 px-8 py-3 bg-red-600 text-white rounded-xl hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-bold text-lg"
          >
            <Save className="w-5 h-5" />
            {saving ? 'Saving...' : 'Save Thresholds'}
          </button>
        </div>
      </div>

      {/* Test Panel */}
      <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
        <div className="p-6 border-b border-slate-100 bg-slate-50">
          <h2 className="font-bold text-slate-700">Test Threshold</h2>
          <p className="text-sm text-slate-500 mt-1">Enter a reading value to check if it would trigger a violation under current thresholds.</p>
        </div>
        <div className="p-6">
          <div className="flex flex-wrap items-end gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Pollutant</label>
              <select
                value={testPollutant}
                onChange={(e) => { setTestPollutant(e.target.value); setTestResult(null); }}
                className="px-3 py-2 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-red-500 focus:border-red-500"
              >
                {thresholds.map(t => (
                  <option key={t.key} value={t.key}>{t.name} ({t.unit})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Reading Value</label>
              <input
                type="number"
                value={testValue}
                onChange={(e) => { setTestValue(e.target.value); setTestResult(null); }}
                step="any"
                min="0"
                placeholder="e.g. 120"
                className="w-36 px-3 py-2 border border-slate-200 rounded-lg text-sm font-mono focus:ring-2 focus:ring-red-500 focus:border-red-500"
              />
            </div>
            <button
              onClick={runTest}
              className="px-6 py-2 bg-red-600 text-white rounded-xl hover:bg-red-700 transition-colors font-semibold text-sm"
            >
              Test
            </button>
          </div>

          {testResult && (
            <div className={`mt-4 p-4 rounded-xl border ${
              testResult.type === 'violation'
                ? 'bg-red-50 border-red-200 text-red-800'
                : testResult.type === 'compliant'
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : 'bg-slate-50 border-slate-200 text-slate-800'
            }`}>
              <div className="flex items-start gap-2">
                {testResult.type === 'violation' ? (
                  <AlertTriangle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
                ) : (
                  <Gauge className="w-5 h-5 text-emerald-600 flex-shrink-0 mt-0.5" />
                )}
                <div>
                  <p className="font-semibold">{testResult.text}</p>
                  {testResult.exceeded && (
                    <p className="text-sm mt-1 opacity-75">
                      This reading would generate a violation ticket on the next detector cycle (runs every 5 minutes).
                    </p>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default PEQSThresholds;
