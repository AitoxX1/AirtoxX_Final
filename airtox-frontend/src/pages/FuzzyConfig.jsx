import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { getFuzzyConfig, updateFuzzyConfig } from '../api/fuzzyConfig';
import { Save, RefreshCw, Brain, AlertTriangle, ChevronDown, ChevronUp, Plus, Trash2 } from 'lucide-react';

const MF_TYPE_LABELS = {
  trimf: 'Triangular (trimf)',
  trapmf: 'Trapezoidal (trapmf)',
  gaussmf: 'Gaussian (gaussmf)',
  gbellmf: 'Bell-shaped (gbellmf)',
  sigmf: 'Sigmoid (sigmf)',
};

const LABEL_COLORS = {
  good: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  moderate: 'bg-yellow-100 text-yellow-800 border-yellow-200',
  unhealthy_sensitive: 'bg-orange-100 text-orange-800 border-orange-200',
  unhealthy: 'bg-red-100 text-red-800 border-red-200',
  very_unhealthy: 'bg-purple-100 text-purple-800 border-purple-200',
  hazardous: 'bg-rose-100 text-rose-800 border-rose-200',
  low: 'bg-blue-100 text-blue-800 border-blue-200',
  moderate: 'bg-yellow-100 text-yellow-800 border-yellow-200',
  high: 'bg-orange-100 text-orange-800 border-orange-200',
  very_high: 'bg-red-100 text-red-800 border-red-200',
};

const FuzzyConfig = () => {
  const { authToken, user } = useAuth();
  const [variables, setVariables] = useState([]);
  const [rules, setRules] = useState([]);
  const [ruleCount, setRuleCount] = useState(0);
  const [ruleVersion, setRuleVersion] = useState(0);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState({ type: '', text: '' });
  const [expandedVar, setExpandedVar] = useState(null);
  const [expandedRuleSection, setExpandedRuleSection] = useState(false);
  const [activeTab, setActiveTab] = useState('variables');

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    setLoading(true);
    try {
      const result = await getFuzzyConfig(authToken);
      setVariables(result.data.variables || []);
      const ruleData = result.data.rules || {};
      setRules(ruleData.rules || []);
      setRuleCount(ruleData.rule_count || 0);
      setRuleVersion(ruleData.version || 0);
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to load fuzzy config: ' + err.message });
    } finally {
      setLoading(false);
    }
  };

  // --- Variable editing ---
  const updateVarField = (index, field, value) => {
    const updated = [...variables];
    updated[index] = { ...updated[index], [field]: value };
    setVariables(updated);
  };

  const updateMembership = (varIndex, mfIndex, field, value) => {
    const updated = [...variables];
    const sets = [...updated[varIndex].membership_sets];
    sets[mfIndex] = { ...sets[mfIndex], [field]: value };
    updated[varIndex] = { ...updated[varIndex], membership_sets: sets };
    setVariables(updated);
  };

  const updateMfParams = (varIndex, mfIndex, paramIndex, value) => {
    const updated = [...variables];
    const sets = [...updated[varIndex].membership_sets];
    const params = [...(sets[mfIndex].params || [])];
    params[paramIndex] = parseFloat(value) || 0;
    sets[mfIndex] = { ...sets[mfIndex], params };
    updated[varIndex] = { ...updated[varIndex], membership_sets: sets };
    setVariables(updated);
  };

  const addMembershipSet = (varIndex) => {
    const updated = [...variables];
    const sets = [...updated[varIndex].membership_sets];
    sets.push({ label: 'new_set', type: 'trimf', params: [0, 25, 50] });
    updated[varIndex] = { ...updated[varIndex], membership_sets: sets };
    setVariables(updated);
  };

  const removeMembershipSet = (varIndex, mfIndex) => {
    const updated = [...variables];
    const sets = [...updated[varIndex].membership_sets];
    sets.splice(mfIndex, 1);
    updated[varIndex] = { ...updated[varIndex], membership_sets: sets };
    setVariables(updated);
  };

  // --- Rule editing ---
  const addRule = () => {
    setRules([...rules, {
      antecedents: [{ var: 'pm25', set: 'good' }],
      operator: 'and',
      consequent: { var: 'aqi', set: 'good' }
    }]);
  };

  const removeRule = (index) => {
    const updated = rules.filter((_, i) => i !== index);
    setRules(updated);
  };

  const updateRule = (index, field, value) => {
    const updated = [...rules];
    updated[index] = { ...updated[index], [field]: value };
    setRules(updated);
  };

  const updateRuleAntecedent = (ruleIndex, antIndex, field, value) => {
    const updated = [...rules];
    const ants = [...updated[ruleIndex].antecedents];
    ants[antIndex] = { ...ants[antIndex], [field]: value };
    updated[ruleIndex] = { ...updated[ruleIndex], antecedents: ants };
    setRules(updated);
  };

  const addAntecedent = (ruleIndex) => {
    const updated = [...rules];
    const ants = [...updated[ruleIndex].antecedents];
    ants.push({ var: 'pm25', set: 'good' });
    updated[ruleIndex] = { ...updated[ruleIndex], antecedents: ants };
    setRules(updated);
  };

  const removeAntecedent = (ruleIndex, antIndex) => {
    const updated = [...rules];
    const ants = [...updated[ruleIndex].antecedents];
    ants.splice(antIndex, 1);
    updated[ruleIndex] = { ...updated[ruleIndex], antecedents: ants };
    setRules(updated);
  };

  // --- Save ---
  const saveConfig = async () => {
    setSaving(true);
    setMessage({ type: '', text: '' });

    try {
      const result = await updateFuzzyConfig(authToken, {
        variables: variables.map(v => ({
          name: v.name,
          variable_type: v.variable_type,
          label: v.label,
          range_min: v.range_min,
          range_max: v.range_max,
          resolution: v.resolution,
          unit: v.unit || '',
          membership_sets: v.membership_sets,
        })),
        rules: {
          rules: rules,
        }
      });
      setMessage({ type: 'success', text: result.message || 'Fuzzy config saved!' });
      // Refresh data
      setVariables(result.data.variables || []);
      const ruleData = result.data.rules || {};
      setRules(ruleData.rules || []);
      setRuleCount(ruleData.rule_count || 0);
      setRuleVersion(ruleData.version || 0);
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to save: ' + err.message });
    } finally {
      setSaving(false);
    }
  };

  const getDisplayLabel = (label) => {
    return label.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-800 flex items-center gap-2">
            <Brain className="w-7 h-7 text-purple-600" />
            Fuzzy Logic AQI Config
          </h1>
          <p className="text-slate-500 mt-1">
            Configure membership functions and inference rules for the fuzzy AQI predictor.
            Changes take effect immediately.
          </p>
          <p className="text-xs text-slate-400 mt-1">
            {ruleCount} rules (v{ruleVersion}) &middot; {variables.length} variables
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={fetchConfig}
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
      <div className="bg-purple-50 border border-purple-200 rounded-xl p-4 flex items-start gap-3">
        <Brain className="w-5 h-5 text-purple-600 flex-shrink-0 mt-0.5" />
        <div className="text-sm text-purple-800">
          <strong>How it works:</strong> The fuzzy logic predictor uses <strong>Mamdani inference</strong> with 
          configurable membership functions (triangular, trapezoidal, Gaussian, etc.) and IF-THEN rules. 
          When a prediction is made, all matching rules fire simultaneously (up to the degree they match), 
          and the results are blended via <strong>centroid defuzzification</strong> into a single AQI value. 
          Changes to variables or rules take effect on the <strong>next prediction request</strong>.
        </div>
      </div>

      {/* Tab Switcher */}
      <div className="flex gap-1 bg-slate-100 p-1 rounded-xl w-fit">
        <button
          onClick={() => setActiveTab('variables')}
          className={`px-6 py-2 rounded-lg text-sm font-bold transition-all ${
            activeTab === 'variables' ? 'bg-white text-slate-800 shadow-sm' : 'text-slate-500 hover:text-slate-700'
          }`}
        >
          Variables ({variables.length})
        </button>
        <button
          onClick={() => setActiveTab('rules')}
          className={`px-6 py-2 rounded-lg text-sm font-bold transition-all ${
            activeTab === 'rules' ? 'bg-white text-slate-800 shadow-sm' : 'text-slate-500 hover:text-slate-700'
          }`}
        >
          Rules ({rules.length})
        </button>
      </div>

      {activeTab === 'variables' && (
        <div className="space-y-4">
          {variables.map((v, vi) => (
            <div key={v.name || vi} className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
              {/* Variable Header */}
              <button
                onClick={() => setExpandedVar(expandedVar === vi ? null : vi)}
                className="w-full p-5 flex items-center justify-between hover:bg-slate-50 transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className={`px-3 py-1 rounded-lg text-xs font-bold uppercase ${
                    v.variable_type === 'input' ? 'bg-blue-100 text-blue-700' : 'bg-amber-100 text-amber-700'
                  }`}>
                    {v.variable_type}
                  </div>
                  <div>
                    <span className="font-bold text-slate-800 text-lg">{v.label || v.name}</span>
                    <span className="text-slate-400 ml-2 font-mono text-sm">({v.name})</span>
                  </div>
                  <span className="text-xs text-slate-400 font-mono">
                    [{v.range_min} &ndash; {v.range_max}] {v.unit}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-slate-400">{v.membership_sets?.length || 0} sets</span>
                  {expandedVar === vi ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
                </div>
              </button>

              {/* Variable Details (Expandable) */}
              {expandedVar === vi && (
                <div className="p-5 border-t border-slate-100 space-y-4">
                  {/* Range */}
                  <div className="grid grid-cols-4 gap-4">
                    <div>
                      <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Min</label>
                      <input type="number" value={v.range_min} onChange={(e) => updateVarField(vi, 'range_min', parseFloat(e.target.value) || 0)}
                        className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm font-mono focus:ring-2 focus:ring-purple-500 focus:border-purple-500" step="any" />
                    </div>
                    <div>
                      <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Max</label>
                      <input type="number" value={v.range_max} onChange={(e) => updateVarField(vi, 'range_max', parseFloat(e.target.value) || 0)}
                        className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm font-mono focus:ring-2 focus:ring-purple-500 focus:border-purple-500" step="any" />
                    </div>
                    <div>
                      <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Resolution</label>
                      <input type="number" value={v.resolution} onChange={(e) => updateVarField(vi, 'resolution', parseFloat(e.target.value) || 1)}
                        className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm font-mono focus:ring-2 focus:ring-purple-500 focus:border-purple-500" step="any" min="0.01" />
                    </div>
                    <div>
                      <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Unit</label>
                      <input type="text" value={v.unit || ''} onChange={(e) => updateVarField(vi, 'unit', e.target.value)}
                        className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm font-mono focus:ring-2 focus:ring-purple-500 focus:border-purple-500" />
                    </div>
                  </div>

                  {/* Membership Sets */}
                  <div>
                    <div className="flex items-center justify-between mb-3">
                      <h3 className="text-sm font-bold text-slate-600">Membership Sets</h3>
                      <button onClick={() => addMembershipSet(vi)}
                        className="flex items-center gap-1 px-3 py-1.5 bg-purple-50 text-purple-700 rounded-lg hover:bg-purple-100 transition-colors text-xs font-bold">
                        <Plus className="w-3 h-3" /> Add Set
                      </button>
                    </div>

                    <div className="space-y-2">
                      {v.membership_sets?.map((mf, mi) => (
                        <div key={mi} className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl border border-slate-100">
                          {/* Label */}
                          <div className="w-40">
                            <input type="text" value={mf.label} onChange={(e) => updateMembership(vi, mi, 'label', e.target.value)}
                              className={`w-full px-2 py-1.5 rounded-lg text-xs font-mono font-bold border focus:ring-2 focus:ring-purple-500 ${LABEL_COLORS[mf.label] || 'bg-slate-100 text-slate-700 border-slate-200'}`} />
                          </div>
                          {/* Type */}
                          <select value={mf.type} onChange={(e) => updateMembership(vi, mi, 'type', e.target.value)}
                            className="px-2 py-1.5 border border-slate-200 rounded-lg text-xs font-mono focus:ring-2 focus:ring-purple-500">
                            {Object.entries(MF_TYPE_LABELS).map(([key, label]) => (
                              <option key={key} value={key}>{label}</option>
                            ))}
                          </select>
                          {/* Params */}
                          <div className="flex items-center gap-1 flex-1">
                            {mf.params?.map((p, pi) => (
                              <input key={pi} type="number" value={p} onChange={(e) => updateMfParams(vi, mi, pi, e.target.value)}
                                className="w-20 px-2 py-1.5 border border-slate-200 rounded-lg text-xs font-mono focus:ring-2 focus:ring-purple-500" step="any" />
                            ))}
                          </div>
                          {/* Delete */}
                          <button onClick={() => removeMembershipSet(vi, mi)}
                            className="p-1.5 text-red-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors">
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {activeTab === 'rules' && (
        <div className="space-y-4">
          {/* Rules Header */}
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-500">{rules.length} IF-THEN rules configured</p>
            <button onClick={addRule}
              className="flex items-center gap-1 px-4 py-2 bg-purple-50 text-purple-700 rounded-xl hover:bg-purple-100 transition-colors text-sm font-bold">
              <Plus className="w-4 h-4" /> Add Rule
            </button>
          </div>

          {/* Rules List */}
          <div className="space-y-2">
            {rules.map((rule, ri) => (
              <div key={ri} className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
                <div className="flex items-start justify-between">
                  <div className="flex-1 space-y-3">
                    {/* Antecedents */}
                    <div className="flex items-center flex-wrap gap-2">
                      <span className="text-xs font-bold text-slate-400 uppercase">IF</span>
                      {rule.antecedents.map((ant, ai) => (
                        <React.Fragment key={ai}>
                          {ai > 0 && (
                            <span className="text-xs font-bold text-slate-300 uppercase">AND</span>
                          )}
                          <div className="flex items-center gap-1">
                            <select value={ant.var} onChange={(e) => updateRuleAntecedent(ri, ai, 'var', e.target.value)}
                              className="px-2 py-1 border border-slate-200 rounded-lg text-xs font-mono focus:ring-2 focus:ring-purple-500">
                              {variables.filter(v => v.variable_type === 'input').map(v => (
                                <option key={v.name} value={v.name}>{v.name}</option>
                              ))}
                            </select>
                            <select value={ant.set} onChange={(e) => updateRuleAntecedent(ri, ai, 'set', e.target.value)}
                              className={`px-2 py-1 border border-slate-200 rounded-lg text-xs font-mono focus:ring-2 focus:ring-purple-500 ${LABEL_COLORS[ant.set] || ''}`}>
                              {(() => {
                                const varCfg = variables.find(v => v.name === ant.var);
                                return (varCfg?.membership_sets || []).map(s => (
                                  <option key={s.label} value={s.label}>{s.label.replace(/_/g, ' ')}</option>
                                ));
                              })()}
                            </select>
                            <button onClick={() => removeAntecedent(ri, ai)}
                              className="p-1 text-red-400 hover:text-red-600 rounded transition-colors">
                              <Trash2 className="w-3 h-3" />
                            </button>
                          </div>
                        </React.Fragment>
                      ))}
                      <button onClick={() => addAntecedent(ri)}
                        className="p-1 text-purple-400 hover:text-purple-600 rounded transition-colors">
                        <Plus className="w-3 h-3" />
                      </button>
                    </div>

                    {/* THEN consequent */}
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-slate-400 uppercase">THEN</span>
                      <div className="flex items-center gap-1">
                        <select value={rule.consequent?.var || 'aqi'} onChange={(e) => updateRule(ri, 'consequent', { ...rule.consequent, var: e.target.value })}
                          className="px-2 py-1 border border-slate-200 rounded-lg text-xs font-mono focus:ring-2 focus:ring-purple-500">
                          {variables.filter(v => v.variable_type === 'output').map(v => (
                            <option key={v.name} value={v.name}>{v.name}</option>
                          ))}
                        </select>
                        <span className="text-xs text-slate-300 font-mono">=</span>
                        <select value={rule.consequent?.set || 'good'} onChange={(e) => updateRule(ri, 'consequent', { ...rule.consequent, set: e.target.value })}
                          className={`px-2 py-1 border border-slate-200 rounded-lg text-xs font-mono focus:ring-2 focus:ring-purple-500 ${LABEL_COLORS[rule.consequent?.set] || ''}`}>
                          {(() => {
                            const varCfg = variables.find(v => v.name === (rule.consequent?.var || 'aqi'));
                            return (varCfg?.membership_sets || []).map(s => (
                              <option key={s.label} value={s.label}>{s.label.replace(/_/g, ' ')}</option>
                            ));
                          })()}
                        </select>
                      </div>
                    </div>

                    {/* Preview */}
                    <div className="text-xs text-slate-400 font-mono bg-slate-50 p-2 rounded-lg">
                      IF {rule.antecedents.map(a => `${a.var}=${a.set.replace(/_/g, ' ')}`).join(' AND ')} 
                      THEN {rule.consequent?.var}={rule.consequent?.set.replace(/_/g, ' ')}
                    </div>
                  </div>

                  {/* Delete Rule */}
                  <button onClick={() => removeRule(ri)}
                    className="p-2 text-red-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors ml-2">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}

            {rules.length === 0 && (
              <div className="text-center py-12 text-slate-400">
                <Brain className="w-12 h-12 mx-auto mb-3 opacity-30" />
                <p className="font-semibold">No rules configured</p>
                <p className="text-sm mt-1">Click "Add Rule" to define IF-THEN inference rules.</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Save Button */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 flex items-center justify-between">
        <p className="text-sm text-slate-500">
          <strong>Note:</strong> Changes take effect immediately on the <strong>next prediction</strong>.
          The fuzzy system is rebuilt in-memory when you save.
        </p>
        <button
          onClick={saveConfig}
          disabled={saving}
          className="flex items-center gap-2 px-8 py-3 bg-purple-600 text-white rounded-xl hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-bold text-lg"
        >
          <Save className="w-5 h-5" />
          {saving ? 'Saving...' : 'Save Fuzzy Config'}
        </button>
      </div>
    </div>
  );
};

export default FuzzyConfig;
