import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiGet, apiPut } from '../api/client';
import { Save, RefreshCw, Plus, Trash2, ArrowUp, ArrowDown, AlertTriangle, SlidersHorizontal } from 'lucide-react';

const AQIBreakpoints = () => {
  const { authToken, user } = useAuth();
  const [breakpoints, setBreakpoints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState({ type: '', text: '' });
  const [lastUpdated, setLastUpdated] = useState(null);

  useEffect(() => {
    fetchBreakpoints();
  }, []);

  const fetchBreakpoints = async () => {
    setLoading(true);
    try {
      const data = await apiGet('/api/enforcement/config/aqi-breakpoints/', authToken);
      setBreakpoints(data.breakpoints || []);
      setLastUpdated(data.updated_at || null);
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to load AQI breakpoints: ' + err.message });
    } finally {
      setLoading(false);
    }
  };

  const addBreakpoint = () => {
    const last = breakpoints[breakpoints.length - 1] || { pm_high: 0, aqi_high: 0, order: -1 };
    setBreakpoints([
      ...breakpoints,
      {
        pm_low: last.pm_high + 0.1,
        pm_high: last.pm_high + 50,
        aqi_low: last.aqi_high + 1,
        aqi_high: last.aqi_high + 50,
        category: 'New Category',
        category_key: 'new_category',
        order: breakpoints.length,
      }
    ]);
  };

  const removeBreakpoint = (index) => {
    if (breakpoints.length <= 1) {
      setMessage({ type: 'error', text: 'At least one breakpoint category is required.' });
      return;
    }
    const updated = breakpoints.filter((_, i) => i !== index);
    setBreakpoints(updated);
  };

  const updateBreakpoint = (index, field, value) => {
    const updated = [...breakpoints];
    updated[index] = { ...updated[index], [field]: field.includes('aqi') || field.includes('order') ? parseInt(value) || 0 : (field.includes('pm') ? parseFloat(value) || 0 : value) };
    setBreakpoints(updated);
  };

  const moveBreakpoint = (index, direction) => {
    if (direction === -1 && index === 0) return;
    if (direction === 1 && index === breakpoints.length - 1) return;
    const updated = [...breakpoints];
    const temp = updated[index];
    updated[index] = updated[index + direction];
    updated[index + direction] = temp;
    setBreakpoints(updated);
  };

  const saveBreakpoints = async () => {
    setSaving(true);
    setMessage({ type: '', text: '' });

    // Validate
    for (let i = 0; i < breakpoints.length; i++) {
      const bp = breakpoints[i];
      if (!bp.category || !bp.category_key || bp.pm_low == null || bp.pm_high == null) {
        setMessage({ type: 'error', text: `Row ${i + 1}: All fields are required.` });
        setSaving(false);
        return;
      }
      if (bp.pm_low >= bp.pm_high) {
        setMessage({ type: 'error', text: `Row ${i + 1}: PM Low must be less than PM High.` });
        setSaving(false);
        return;
      }
      if (bp.aqi_low >= bp.aqi_high) {
        setMessage({ type: 'error', text: `Row ${i + 1}: AQI Low must be less than AQI High.` });
        setSaving(false);
        return;
      }
    }

    try {
      const result = await apiPut('/api/enforcement/config/aqi-breakpoints/update/', authToken, {
        breakpoints: breakpoints.map((bp, i) => ({ ...bp, order: i }))
      });
      setMessage({ type: 'success', text: result.message || 'AQI breakpoints updated successfully!' });
      setLastUpdated(result.updated_at || null);
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to save: ' + err.message });
    } finally {
      setSaving(false);
    }
  };

  const getCategoryBadge = (categoryKey) => {
    const colors = {
      good: 'bg-emerald-100 text-emerald-800 border-emerald-300',
      moderate: 'bg-yellow-100 text-yellow-800 border-yellow-300',
      unhealthy_sensitive: 'bg-orange-100 text-orange-800 border-orange-300',
      unhealthy: 'bg-red-100 text-red-800 border-red-300',
      very_unhealthy: 'bg-purple-100 text-purple-800 border-purple-300',
      hazardous: 'bg-rose-100 text-rose-800 border-rose-300',
    };
    return colors[categoryKey] || 'bg-slate-100 text-slate-800 border-slate-300';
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
            <SlidersHorizontal className="w-7 h-7 text-red-600" />
            AQI Breakpoint Configuration
          </h1>
          <p className="text-slate-500 mt-1">
            Define the PM2.5 → AQI conversion table. These breakpoints are applied <strong>system-wide</strong> to all sensors and organizations.
          </p>
          {lastUpdated && (
            <p className="text-xs text-slate-400 mt-1">
              Last updated: {new Date(lastUpdated).toLocaleString()}
            </p>
          )}
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={fetchBreakpoints}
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
          <strong>Important:</strong> Changes to AQI breakpoints take effect immediately for all new sensor readings and dashboard calculations. 
          Historical data retains its original AQI values. Ensure breakpoint ranges are contiguous with no gaps.
        </div>
      </div>

      {/* Breakpoint Table */}
      <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
        <div className="p-6 border-b border-slate-100 bg-slate-50 flex items-center justify-between">
          <h2 className="font-bold text-slate-700">Breakpoint Categories ({breakpoints.length})</h2>
          <button
            onClick={addBreakpoint}
            className="flex items-center gap-2 px-4 py-2 bg-emerald-600 text-white rounded-xl hover:bg-emerald-700 transition-colors text-sm font-semibold"
          >
            <Plus className="w-4 h-4" />
            Add Category
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50/50">
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider w-12">#</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">PM2.5 Low (µg/m³)</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">PM2.5 High (µg/m³)</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">AQI Low</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">AQI High</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Category Key</th>
                <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Display Name</th>
                <th className="px-4 py-3 text-center text-xs font-bold text-slate-500 uppercase tracking-wider w-24">Actions</th>
              </tr>
            </thead>
            <tbody>
              {breakpoints.map((bp, index) => (
                <tr key={index} className={`border-b border-slate-50 ${index % 2 === 0 ? 'bg-white' : 'bg-slate-50/30'}`}>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-1 rounded text-xs font-bold border ${getCategoryBadge(bp.category_key)}`}>
                      {index + 1}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <input
                      type="number"
                      value={bp.pm_low}
                      onChange={(e) => updateBreakpoint(index, 'pm_low', e.target.value)}
                      step="0.1"
                      className="w-24 px-2 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-red-500 focus:border-red-500"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <input
                      type="number"
                      value={bp.pm_high}
                      onChange={(e) => updateBreakpoint(index, 'pm_high', e.target.value)}
                      step="0.1"
                      className="w-24 px-2 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-red-500 focus:border-red-500"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <input
                      type="number"
                      value={bp.aqi_low}
                      onChange={(e) => updateBreakpoint(index, 'aqi_low', e.target.value)}
                      className="w-20 px-2 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-red-500 focus:border-red-500"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <input
                      type="number"
                      value={bp.aqi_high}
                      onChange={(e) => updateBreakpoint(index, 'aqi_high', e.target.value)}
                      className="w-20 px-2 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-red-500 focus:border-red-500"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <input
                      type="text"
                      value={bp.category_key}
                      onChange={(e) => updateBreakpoint(index, 'category_key', e.target.value)}
                      className="w-36 px-2 py-1.5 border border-slate-200 rounded-lg text-sm font-mono focus:ring-2 focus:ring-red-500 focus:border-red-500"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <input
                      type="text"
                      value={bp.category}
                      onChange={(e) => updateBreakpoint(index, 'category', e.target.value)}
                      className="w-40 px-2 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-red-500 focus:border-red-500"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-center gap-1">
                      <button
                        onClick={() => moveBreakpoint(index, -1)}
                        disabled={index === 0}
                        className="p-1.5 rounded-lg hover:bg-slate-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                        title="Move up"
                      >
                        <ArrowUp className="w-4 h-4 text-slate-500" />
                      </button>
                      <button
                        onClick={() => moveBreakpoint(index, 1)}
                        disabled={index === breakpoints.length - 1}
                        className="p-1.5 rounded-lg hover:bg-slate-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                        title="Move down"
                      >
                        <ArrowDown className="w-4 h-4 text-slate-500" />
                      </button>
                      <button
                        onClick={() => removeBreakpoint(index)}
                        className="p-1.5 rounded-lg hover:bg-red-50 text-slate-400 hover:text-red-600 transition-colors"
                        title="Remove"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Save Button */}
        <div className="p-6 border-t border-slate-200 flex justify-end">
          <button
            onClick={saveBreakpoints}
            disabled={saving}
            className="flex items-center gap-2 px-8 py-3 bg-red-600 text-white rounded-xl hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-bold text-lg"
          >
            <Save className="w-5 h-5" />
            {saving ? 'Saving...' : 'Save Breakpoints'}
          </button>
        </div>
      </div>

      {/* Preview */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6">
        <h2 className="font-bold text-slate-700 mb-4">Category Preview</h2>
        <div className="flex flex-wrap gap-3">
          {breakpoints.map((bp, index) => (
            <span key={index} className={`px-4 py-2 rounded-full text-sm font-bold border ${getCategoryBadge(bp.category_key)}`}>
              {bp.category} ({bp.aqi_low}-{bp.aqi_high})
            </span>
          ))}
        </div>
      </div>
    </div>
  );
};

export default AQIBreakpoints;
