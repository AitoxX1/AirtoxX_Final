import { useState, useEffect, useCallback } from 'react';
import { ShieldAlert, CheckCircle, AlertTriangle, Gavel, MapPin, Clock, BarChart3, Download, Calculator } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useViolations } from '../hooks/useViolations';
import { getViolationStatistics, getEnforcementSummary, getZoneComplianceSummary, getAlerts, createViolation as apiCreateViolation, calculateFinePreview as apiCalcFine } from '../api/violations';
import { getFacilities } from '../api/facilities';
import { getTelemetryData } from '../api/telemetry';
import { StatCard } from '../components/ui/StatCard';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { getSeverityStyle } from '../utils/styles';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { CustomTooltip } from '../components/ui/Charts';
import { usePermissions } from '../hooks/usePermissions';

export default function EnforcementDashboardPage({ showToast, onNavigate }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const { violations } = useViolations(authToken);
  const [facilities, setFacilities] = useState([]);
  const [violationStats, setViolationStats] = useState(null);
  const [enforcementSummary, setEnforcementSummary] = useState(null);
  const [zoneCompliance, setZoneCompliance] = useState([]);
  const [epaAlerts, setEpaAlerts] = useState([]);
  const [showViolationForm, setShowViolationForm] = useState(false);
  const [finePreview, setFinePreview] = useState(null);
  const [selectedFacilityReadings, setSelectedFacilityReadings] = useState([]);
  const [violationFormData, setViolationFormData] = useState({
    facility_id: '', violation_type: 'pm25_exceeded', severity_level: 'minor',
    threshold_percentage: 0, description: '', evidence_data: {},
  });

  const fetchEpaData = useCallback(async () => {
    if (!authToken) return;
    try {
      const [statsData, summaryData, zoneData, alertsData, facData] = await Promise.all([
        getViolationStatistics(authToken),
        getEnforcementSummary(authToken),
        getZoneComplianceSummary(authToken),
        getAlerts(authToken, 60),
        getFacilities(authToken),
      ]);
      setViolationStats(statsData);
      setEnforcementSummary(summaryData);
      setZoneCompliance(zoneData.zones || []);
      setEpaAlerts(alertsData.alerts || []);
      
      // Handle paginated response: {status: 'success', results: [...]}
      let facilitiesData = [];
      if (facData && facData.results && Array.isArray(facData.results)) {
        facilitiesData = facData.results;
      } else if (facData && facData.data && Array.isArray(facData.data)) {
        facilitiesData = facData.data;
      } else if (Array.isArray(facData)) {
        facilitiesData = facData;
      }
      
      setFacilities(facilitiesData);
    } catch (err) {
      console.error('Error fetching enforcement dashboard data:', err);
      setZoneCompliance([]);
      setEpaAlerts([]);
    }
  }, [authToken]);

  useEffect(() => { fetchEpaData(); }, [fetchEpaData]);
  useEffect(() => { const i = setInterval(fetchEpaData, 30000); return () => clearInterval(i); }, [fetchEpaData]);

  // Fetch sensor readings when facility is selected
  useEffect(() => {
    if (violationFormData.facility_id && authToken) {
      const fetchReadings = async () => {
        try {
          const data = await getTelemetryData(authToken, violationFormData.facility_id);
          setSelectedFacilityReadings(data.results || data.slice(0, 10) || []);
        } catch (err) {
          console.error('Error fetching facility readings:', err);
          setSelectedFacilityReadings([]);
        }
      };
      fetchReadings();
    } else {
      setSelectedFacilityReadings([]);
    }
  }, [violationFormData.facility_id, authToken]);

  const stats = violationStats || {};
  const recentViolations = violations.slice(0, 5);
  const criticalAlerts = epaAlerts.filter(a => a.severity === 'critical');

  const chartData = violationStats?.monthly_trends?.map(t => ({
    month: t.month || '', violations: t.violations || 0, resolved: t.resolved || 0,
  })) || [];

  return (
    <div className="p-8 space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-slate-800">Enforcement Dashboard</h1>
          <p className="text-slate-400 text-sm mt-0.5">Cross-organization oversight — All zones, all facilities</p>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard label="Total Violations" value={stats.total_violations || 0} icon={AlertTriangle} color="text-red-600" bg="bg-red-50" />
        <StatCard label="Open" value={stats.open_violations || 0} icon={ShieldAlert} color="text-amber-600" bg="bg-amber-50" />
        <StatCard label="Resolved" value={stats.resolved_violations || 0} icon={CheckCircle} color="text-emerald-600" bg="bg-emerald-50" />
        <StatCard label="Critical Alerts" value={criticalAlerts.length} icon={Gavel} color="text-purple-600" bg="bg-purple-50" trend={criticalAlerts.length > 0 ? 'up' : 'down'} trendVal={criticalAlerts.length > 0 ? 'Active' : 'Clear'} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <h3 className="font-black text-slate-800 mb-4">Monthly Trends</h3>
          <ResponsiveContainer width="100%" height={250}>
            <AreaChart data={chartData}>
              <defs>
                <linearGradient id="violGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#EF4444" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#EF4444" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="month" tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="violations" stroke="#EF4444" fill="url(#violGrad)" strokeWidth={2} />
              <Area type="monotone" dataKey="resolved" stroke="#10B981" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-black text-slate-800">Zone Compliance</h3>
          </div>
          <div className="space-y-3">
            {zoneCompliance.length === 0 ? (
              <p className="text-slate-400 text-sm text-center py-8">No zone data available</p>
            ) : (
              zoneCompliance.slice(0, 5).map((zone, i) => (
                <div key={i} className="flex items-center justify-between p-4 bg-slate-50 rounded-xl">
                  <div className="flex items-center gap-2">
                    <MapPin size={14} className="text-slate-400" />
                    <p className="font-bold text-slate-700 text-sm">{zone.zone_name || 'Unknown'}</p>
                  </div>
                  <Badge text={`${(zone.compliance_rate || 0).toFixed(0)}%`} className={(zone.compliance_rate || 0) >= 90 ? 'bg-emerald-100 text-emerald-600' : (zone.compliance_rate || 0) >= 70 ? 'bg-yellow-100 text-yellow-600' : 'bg-red-100 text-red-600'} />
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-black text-slate-800">Recent Violations</h3>
            <button onClick={() => onNavigate('violations')} className="text-xs text-emerald-500 font-bold hover:underline">View All →</button>
          </div>
          <div className="space-y-3">
            {recentViolations.length === 0 ? (
              <div className="text-center py-8 text-slate-400"><CheckCircle size={24} className="mx-auto mb-2 text-emerald-300" /><p className="text-sm">No recent violations</p></div>
            ) : (
              recentViolations.map((v, i) => (
                <div key={i} className="flex items-center justify-between p-3 bg-red-50/50 rounded-xl border border-red-100">
                  <div className="flex items-center gap-3">
                    <AlertTriangle size={16} className="text-red-500" />
                    <div>
                      <p className="font-bold text-slate-700 text-sm">{v.facility_name || 'Unknown'}</p>
                      <p className="text-[10px] text-slate-400">{v.violation_type?.replace(/_/g, ' ') || 'Violation'} — {v.zone || 'Industrial Zone'}</p>
                    </div>
                  </div>
                  <Badge text={v.severity_level || 'High'} className={getSeverityStyle(v.severity_level || 'High')} />
                </div>
              ))
            )}
          </div>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-black text-slate-800">Critical Alerts</h3>
            <span className="text-xs text-red-500 font-bold">{criticalAlerts.length} active</span>
          </div>
          <div className="space-y-3">
            {criticalAlerts.length === 0 ? (
              <div className="text-center py-8 text-slate-400"><CheckCircle size={24} className="mx-auto mb-2 text-emerald-300" /><p className="text-sm">No critical alerts</p></div>
            ) : (
              criticalAlerts.slice(0, 5).map((alert, i) => (
                <div key={i} className="flex items-center justify-between p-3 bg-red-50 rounded-xl border border-red-100">
                  <div className="flex items-center gap-3">
                    <AlertTriangle size={16} className="text-red-500" />
                    <div>
                      <p className="font-bold text-slate-700 text-sm">{alert.facility_name || 'Unknown'}</p>
                      <p className="text-[10px] text-slate-400">{alert.pollutant} — {alert.zone}</p>
                    </div>
                  </div>
                  <span className="text-[10px] font-bold text-slate-400">{alert.timestamp ? new Date(alert.timestamp).toLocaleTimeString() : 'Now'}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-gradient-to-br from-slate-800 to-slate-900 p-6 rounded-2xl text-white">
          <h3 className="font-black text-lg mb-4">Quick Actions</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <button onClick={() => setShowViolationForm(true)} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
              <Gavel size={24} className="mx-auto mb-2 text-red-400" />
              <p className="text-xs font-bold">Create Violation</p>
            </button>
            <button onClick={() => {}} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
              <Calculator size={24} className="mx-auto mb-2 text-emerald-400" />
              <p className="text-xs font-bold">Fine Calculator</p>
            </button>
            <button onClick={() => onNavigate('violations')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
              <ShieldAlert size={24} className="mx-auto mb-2 text-red-400" />
              <p className="text-xs font-bold">All Violations</p>
            </button>
            <button onClick={() => onNavigate('fines')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
              <BarChart3 size={24} className="mx-auto mb-2 text-blue-400" />
              <p className="text-xs font-bold">Reports</p>
            </button>
          </div>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <h3 className="font-black text-slate-800 mb-4">Alerts & Notifications</h3>
          <div className="space-y-3">
            {epaAlerts.slice(0, 5).map((alert, i) => (
              <div key={i} className={`flex items-center justify-between p-3 rounded-xl border ${alert.severity === 'critical' ? 'bg-red-50 border-red-100' : 'bg-orange-50 border-orange-100'}`}>
                <div className="flex items-center gap-3">
                  <AlertTriangle size={16} className={alert.severity === 'critical' ? 'text-red-500' : 'text-orange-500'} />
                  <div>
                    <p className="font-bold text-slate-700 text-sm">{alert.facility_name || 'Unknown'}</p>
                    <p className="text-[10px] text-slate-400">{alert.pollutant} — {alert.zone}</p>
                  </div>
                </div>
                <Badge text={alert.severity || 'Info'} className={alert.severity === 'critical' ? 'bg-red-100 text-red-600' : 'bg-orange-100 text-orange-600'} />
              </div>
            ))}
          </div>
        </div>
      </div>

      {showViolationForm && (
        <Modal isOpen={showViolationForm} onClose={() => setShowViolationForm(false)} title="Create Violation">
          <div className="p-6 space-y-4">
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Facility</label>
              <select value={violationFormData.facility_id} onChange={e => setViolationFormData({ ...violationFormData, facility_id: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm">
                <option value="">Select facility</option>
                {(Array.isArray(facilities) ? facilities : []).map((f, idx) => {
                  console.log(`📋 Rendering facility ${idx}:`, f.id, f.name);
                  return <option key={f.id} value={f.id}>{f.name}</option>;
                })}
              </select>
              {(!Array.isArray(facilities) || facilities.length === 0) && (
                <p className="text-xs text-amber-600 mt-1">⚠️ Facilities: {JSON.stringify(facilities)}</p>
              )}
            </div>

            {/* Sensor Readings Display */}
            {selectedFacilityReadings.length > 0 && (
              <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
                <h4 className="text-xs font-bold text-blue-800 mb-2 uppercase">Recent Sensor Readings</h4>
                <div className="space-y-2 max-h-40 overflow-y-auto">
                  {selectedFacilityReadings.slice(0, 5).map((reading, idx) => (
                    <div key={idx} className="bg-white rounded-lg p-2 text-xs">
                      <div className="flex justify-between items-center">
                        <span className="font-bold text-slate-700">{reading.sensor_node_id || 'Sensor'}</span>
                        <span className="text-slate-400">{reading.timestamp ? new Date(reading.timestamp).toLocaleString() : 'N/A'}</span>
                      </div>
                      <div className="grid grid-cols-3 gap-2 mt-1">
                        <span className="text-slate-600">PM2.5: <b>{reading.pm25?.toFixed(2) || 'N/A'}</b></span>
                        <span className="text-slate-600">PM10: <b>{reading.pm10?.toFixed(2) || 'N/A'}</b></span>
                        <span className="text-slate-600">CO: <b>{reading.co?.toFixed(2) || 'N/A'}</b></span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Type</label>
                <select value={violationFormData.violation_type} onChange={e => setViolationFormData({ ...violationFormData, violation_type: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm">
                  <option value="pm25_exceeded">PM2.5 Exceeded</option>
                  <option value="pm10_exceeded">PM10 Exceeded</option>
                  <option value="co_exceeded">CO Exceeded</option>
                  <option value="no2_exceeded">NO2 Exceeded</option>
                  <option value="voc_exceeded">VOC Exceeded</option>
                  <option value="license_expired">License Expired</option>
                  <option value="sensor_offline">Sensor Offline</option>
                  <option value="data_tampering">Data Tampering</option>
                  <option value="unauthorized_discharge">Unauthorized Discharge</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Severity</label>
                <select value={violationFormData.severity_level} onChange={e => setViolationFormData({ ...violationFormData, severity_level: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm">
                  <option value="minor">Minor</option>
                  <option value="moderate">Moderate</option>
                  <option value="major">Major</option>
                  <option value="critical">Critical</option>
                </select>
              </div>
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Threshold Exceeded (%)</label>
              <input type="number" value={violationFormData.threshold_percentage} onChange={e => setViolationFormData({ ...violationFormData, threshold_percentage: parseFloat(e.target.value) || 0 })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
            </div>
            <div className="flex gap-3">
              <button onClick={async () => {
                try {
                  const result = await apiCreateViolation(authToken, violationFormData);
                  showToast?.('Violation created successfully');
                  setShowViolationForm(false);
                  fetchEpaData();
                } catch (err) { showToast?.(err.message, 'error'); }
              }} className="flex-1 bg-red-600 text-white py-3 rounded-xl font-bold hover:bg-red-700">
                Create Violation
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}