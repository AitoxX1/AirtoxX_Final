import { useState, useEffect, useCallback } from 'react';
import { AlertTriangle, AlertOctagon, MapPin, Clock, Filter, CheckCircle, HelpCircle, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getAlerts } from '../api/violations';
import { Badge } from '../components/ui/Badge';
import { usePermissions } from '../hooks/usePermissions';

export default function AlertsPage({ showToast }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const [epaAlerts, setEpaAlerts] = useState([]);

  const fetchAlerts = useCallback(async () => {
    if (!authToken) return;
    try {
      const data = await getAlerts(authToken, 60);
      setEpaAlerts(data.alerts || []);
    } catch (err) {
      console.error('Error fetching alerts:', err);
      setEpaAlerts([]);
    }
  }, [authToken]);

  useEffect(() => { fetchAlerts(); }, [fetchAlerts]);
  useEffect(() => { const i = setInterval(fetchAlerts, 30000); return () => clearInterval(i); }, [fetchAlerts]);

  const criticalCount = epaAlerts.filter(a => a.severity === 'critical' || a.status === 'Critical').length;
  const [activeTooltip, setActiveTooltip] = useState(null);

  // Help tooltip content
  const tooltipContent = {
    'zone-alerts': 'Real-time alerts for hazardous emissions exceeding safety thresholds. Critical alerts require immediate action.',
    'severity-levels': {
      'critical': 'Immediate danger - emission levels severely exceed limits. Requires emergency response.',
      'high': 'Serious violation - significant threshold exceedance. Action needed within hours.',
      'medium': 'Moderate concern - approaching limits. Monitor closely and investigate.',
      'low': 'Minor deviation - slight threshold breach. Review during next inspection.'
    }
  };

  const toggleTooltip = (key) => {
    setActiveTooltip(activeTooltip === key ? null : key);
  };

  return (
    <div className="p-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="relative">
          <h1 className="text-2xl font-black text-slate-800 flex items-center gap-2">
            Zone Alerts
            <button onClick={() => toggleTooltip('zone-alerts')} className="text-slate-400 hover:text-red-600 transition-colors" title="What is this?">
              <HelpCircle size={18} />
            </button>
          </h1>
          {activeTooltip === 'zone-alerts' && (
            <div className="absolute top-10 left-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-72">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['zone-alerts']}
            </div>
          )}
          <p className="text-slate-400 text-sm mt-0.5">Real-time hazardous emission triggers by location</p>
        </div>
        <div className="flex items-center gap-3">
          {criticalCount > 0 && (
            <div className="bg-red-50 border border-red-200 text-red-600 px-4 py-2 rounded-xl text-sm font-bold flex items-center gap-2 animate-pulse">
              <AlertOctagon size={16} /> {criticalCount} CRITICAL ACTIVE
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4">
        {epaAlerts.length === 0 ? (
          <div className="bg-white p-12 rounded-2xl border border-slate-100 text-center">
            <AlertTriangle size={48} className="mx-auto mb-4 text-slate-200" />
            <h3 className="text-lg font-black text-slate-400 mb-2">No Active Alerts</h3>
            <p className="text-slate-300 text-sm">All zones are operating within normal parameters.</p>
          </div>
        ) : (
          epaAlerts.map((alert, i) => (
            <div key={i} className={`p-6 bg-white rounded-2xl border shadow-sm hover:shadow-md transition-all duration-200 ${(alert.severity === 'critical' || alert.status === 'Critical') ? 'border-red-200 hover:border-red-300' : 'border-orange-200 hover:border-orange-300'}`}>
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-start gap-4">
                  <div className={`p-3 rounded-2xl flex-shrink-0 ${(alert.severity === 'critical' || alert.status === 'Critical') ? 'bg-red-50' : 'bg-orange-50'}`}>
                    <AlertTriangle size={24} className={(alert.severity === 'critical' || alert.status === 'Critical') ? 'text-red-500' : 'text-orange-500'} />
                  </div>
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <h4 className="font-black text-slate-800">{alert.facility_name || alert.facility || 'Unknown'}</h4>
                      <Badge text={alert.severity || alert.status || 'Info'} className={(alert.severity === 'critical' || alert.status === 'Critical') ? 'bg-red-100 text-red-600' : 'bg-orange-100 text-orange-600'} />
                    </div>
                    <div className="flex items-center gap-1 mt-1">
                      <MapPin size={11} className="text-slate-400" />
                      <p className="text-xs text-slate-400">{alert.zone_name || alert.zone || 'N/A'}</p>
                    </div>
                    <p className="text-sm font-semibold text-slate-700 mt-2">
                      {alert.violation_type || alert.pollutant || 'Violation'}: <span className={(alert.severity === 'critical' || alert.status === 'Critical') ? 'text-red-600' : 'text-orange-600'}>{alert.threshold_percentage ? `${alert.threshold_percentage}% over limit` : alert.value || 'N/A'}</span>
                    </p>
                  </div>
                </div>
                <div className="flex sm:flex-col items-center sm:items-end gap-3 sm:gap-1 sm:text-right">
                  <div className="flex items-center gap-1 text-xs text-slate-400">
                    <Clock size={11} /> {alert.created_at ? new Date(alert.created_at).toLocaleDateString() : alert.time || ''}
                  </div>
                  <p className="text-[10px] text-slate-400 font-mono">{alert.node_id || alert.nodeId || ''}</p>
                  {hasPermission('canManageFines') && (
                    <button onClick={() => { showToast?.(`Inspection dispatched for ${alert.facility_name || alert.facility}`); }} className="mt-2 text-xs font-bold text-emerald-600 border border-emerald-200 rounded-lg px-3 py-1.5 hover:bg-emerald-50 transition-colors whitespace-nowrap">
                      Dispatch Inspection
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
