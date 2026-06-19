import { useState, useEffect, useCallback } from 'react';
import { CheckCircle, ShieldAlert, History, UserPlus, Gavel, Clock, MapPin } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useViolations } from '../hooks/useViolations';
import { getFacilities } from '../api/facilities';
import { getTelemetryData, getDashboardStats, predictAQIFuzzy } from '../api/telemetry';
import { StatCard } from '../components/ui/StatCard';
import { Badge } from '../components/ui/Badge';
import { getSeverityStyle, getStatusStyle } from '../utils/styles';
import { ResponsiveContainer, AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { CustomTooltip } from '../components/ui/Charts';

export default function DashboardPage({ onNavigate, showToast }) {
  const { authToken, user } = useAuth();
  const { violations } = useViolations(authToken);
  const [facilities, setFacilities] = useState([]);
  const [telemetryData, setTelemetryData] = useState([]);
  const [dashboardStats, setDashboardStats] = useState(null);
  const [fuzzyPrediction, setFuzzyPrediction] = useState(null);
  const [fuzzyLoading, setFuzzyLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const role = user?.role || 'facility_manager';
  const isOwnerOrManager = role === 'facility_owner' || role === 'facility_manager';

  const fetchData = useCallback(async () => {
    if (!authToken) return;
    setLoading(true);
    try {
      const [facRes, telRes, statsRes] = await Promise.all([
        getFacilities(authToken),
        getTelemetryData(authToken),
        getDashboardStats(authToken),
      ]);
      setFacilities(facRes.data || facRes.results || facRes || []);
      setTelemetryData(Array.isArray(telRes.data) ? telRes.data : telRes.results || telRes || []);
      setDashboardStats(statsRes);
    } catch (err) {
      console.error('Error fetching dashboard data:', err);
      showToast?.('Failed to load dashboard data', 'error');
      setFacilities([]);
      setTelemetryData([]);
    } finally {
      setLoading(false);
    }
  }, [authToken]);

  useEffect(() => { fetchData(); }, [fetchData]);

  // Fetch fuzzy AQI prediction for the first facility
  useEffect(() => {
    if (!authToken || facilities.length === 0) return;
    const firstFacility = facilities[0];
    if (!firstFacility?.id) return;

    const fetchFuzzy = async () => {
      setFuzzyLoading(true);
      try {
        const res = await predictAQIFuzzy(authToken, {
          facility_id: firstFacility.id,
          prediction_hours: 24
        });
        if (res?.status === 'success' && res?.data) {
          setFuzzyPrediction(res.data);
        }
      } catch (err) {
        console.error('Fuzzy prediction error:', err);
      } finally {
        setFuzzyLoading(false);
      }
    };
    fetchFuzzy();
  }, [authToken, facilities]);

  useEffect(() => {
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, [fetchData]);

  const stats = dashboardStats?.data?.summary || {};
  const ownerViolations = violations.slice(0, 3);
  const aqiData = (Array.isArray(telemetryData) ? telemetryData : []).slice(0, 12).map((r, i) => ({
    time: r.timestamp ? new Date(r.timestamp).toLocaleTimeString() : `T${i}`,
    aqi: r.aqi || 0,
    pm25: r.pm25 || 0,
  })).reverse();

  return (
    <div className="space-y-4 sm:space-y-6">
      <div>
        <h1 className="text-xl sm:text-2xl font-black text-slate-800">
          {isOwnerOrManager ? 'Facility Dashboard' : 'Air Quality Overview'}
        </h1>
        <p className="text-slate-400 text-xs sm:text-sm mt-0.5">
          {isOwnerOrManager
            ? `Live monitoring for ${user?.organization_name || 'your facility'}`
            : 'Cross-organization air quality monitoring'}
        </p>
      </div>

      {/* Row 1: PM readings */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3 sm:gap-5">
        <StatCard label="Active Sensors" value={stats.active_devices || 0} icon={ShieldAlert} color="text-blue-600" bg="bg-blue-50" />
        <StatCard label="Avg PM1.0" value={`${(stats.avg_pm1_0 || 0).toFixed(1)} µg`} icon={History} color="text-indigo-600" bg="bg-indigo-50" />
        <StatCard label="Avg PM2.5" value={`${(stats.avg_pm25 || 0).toFixed(1)} µg`} icon={History} color="text-emerald-600" bg="bg-emerald-50" trend={stats.avg_pm25 > 75 ? 'up' : 'down'} trendVal={stats.avg_pm25 > 75 ? 'High' : 'Good'} />
        <StatCard label="Avg PM10" value={`${(stats.avg_pm10 || 0).toFixed(1)} µg`} icon={History} color="text-amber-600" bg="bg-amber-50" />
        <StatCard label="Violations" value={violations.length} icon={Gavel} color="text-red-600" bg="bg-red-50" />
      </div>

      {/* Row 2: Gas concentrations + environmental */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3 sm:gap-5">
        <StatCard label="CO (ppm)" value={`${(stats.avg_co || 0).toFixed(2)}`} icon={ShieldAlert} color="text-red-600" bg="bg-red-50" />
        <StatCard label="NO₂ (ppb)" value={`${(stats.avg_no2 || 0).toFixed(1)}`} icon={ShieldAlert} color="text-orange-600" bg="bg-orange-50" />
        <StatCard label="NH₃ (ppm)" value={`${(stats.avg_nh3 || 0).toFixed(2)}`} icon={ShieldAlert} color="text-purple-600" bg="bg-purple-50" />
        <StatCard label="Temp" value={`${(stats.avg_temperature || 0).toFixed(1)}°C`} icon={History} color="text-teal-600" bg="bg-teal-50" />
        <StatCard label="Humidity" value={`${(stats.avg_humidity || 0).toFixed(1)}%`} icon={History} color="text-cyan-600" bg="bg-cyan-50" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
        <div className="bg-white dark:bg-slate-800 p-4 sm:p-6 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm">
          <h3 className="font-black text-slate-800 dark:text-white mb-4 text-base sm:text-lg">AQI Trend</h3>
          <ResponsiveContainer width="100%" height={250}>
            <AreaChart data={aqiData}>
              <defs>
                <linearGradient id="aqiGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10B981" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="time" tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="aqi" stroke="#10B981" fill="url(#aqiGradient)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white dark:bg-slate-800 p-4 sm:p-6 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm">
          <h3 className="font-black text-slate-800 dark:text-white mb-4 text-base sm:text-lg">PM2.5 Levels</h3>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={aqiData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="time" tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="pm25" fill="#F59E0B" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Fuzzy Logic AQI Prediction Widget */}
      {fuzzyPrediction && (
        <div className="bg-white dark:bg-slate-800 p-4 sm:p-6 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-black text-slate-800 dark:text-white text-base sm:text-lg">AI AQI Forecast (Fuzzy Logic)</h3>
              <p className="text-xs text-slate-400 mt-0.5">
                {fuzzyPrediction.facility_name} · {fuzzyPrediction.confidence_level} confidence · {fuzzyPrediction.predicted_aqi?.length || 0}h forecast
              </p>
            </div>
            <span className="text-xs bg-purple-100 text-purple-600 px-2.5 py-1 rounded-full font-bold">
              Method: {fuzzyPrediction.method}
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
            {fuzzyPrediction.inputs && Object.entries(fuzzyPrediction.inputs).map(([key, val]) => (
              <div key={key} className="bg-slate-50 dark:bg-slate-700/50 rounded-xl p-3">
                <p className="text-[10px] text-slate-400 uppercase font-bold">{key}</p>
                <p className="text-sm font-bold text-slate-700 dark:text-slate-200">{val}</p>
              </div>
            ))}
          </div>
          <div className="h-24 sm:h-28">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={(fuzzyPrediction.predicted_aqi || []).map((v, i) => ({
                hour: `T+${i}`,
                aqi: v,
                lower: fuzzyPrediction.confidence_intervals?.[i]?.lower || v,
                upper: fuzzyPrediction.confidence_intervals?.[i]?.upper || v
              }))}>
                <defs>
                  <linearGradient id="fuzzyGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="hour" tick={{ fontSize: 9, fill: '#94a3b8' }} interval={3} />
                <YAxis tick={{ fontSize: 9, fill: '#94a3b8' }} domain={[0, 500]} />
                <Tooltip content={<CustomTooltip />} />
                <Area type="monotone" dataKey="aqi" stroke="#8B5CF6" fill="url(#fuzzyGrad)" strokeWidth={2} />
                <Area type="monotone" dataKey="upper" stroke="#8B5CF6" strokeWidth={0} fill="#8B5CF6" fillOpacity={0.08} />
                <Area type="monotone" dataKey="lower" stroke="#8B5CF6" strokeWidth={0} fill="#8B5CF6" fillOpacity={0.08} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className="flex items-center justify-between mt-3 pt-3 border-t border-slate-100 dark:border-slate-700">
            <div className="flex items-center gap-3">
              <span className="text-[10px] bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400 px-2 py-1 rounded-full font-bold">
                Peak: {Math.max(...(fuzzyPrediction.predicted_aqi || [0]))}
              </span>
              <span className="text-[10px] bg-emerald-100 dark:bg-emerald-900/30 text-emerald-600 dark:text-emerald-400 px-2 py-1 rounded-full font-bold">
                Base: {fuzzyPrediction.base_sensor_aqi}
              </span>
            </div>
            <span className="text-[10px] text-slate-400">
              Sensor: {fuzzyPrediction.sensor_timestamp ? new Date(fuzzyPrediction.sensor_timestamp).toLocaleString() : 'N/A'}
            </span>
          </div>
        </div>
      )}

      {fuzzyLoading && (
        <div className="bg-white dark:bg-slate-800 p-6 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm text-center">
          <div className="animate-pulse flex flex-col items-center gap-2">
            <div className="h-4 w-48 bg-slate-200 dark:bg-slate-700 rounded"></div>
            <div className="h-20 w-full bg-slate-100 dark:bg-slate-700/50 rounded-xl"></div>
            <p className="text-xs text-slate-400">Generating fuzzy logic AQI forecast...</p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
        <div className="bg-white dark:bg-slate-800 p-4 sm:p-6 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-black text-slate-800 dark:text-white text-base sm:text-lg">Recent Violations</h3>
            <button onClick={() => onNavigate('violations')} className="text-xs text-emerald-500 font-bold hover:underline">View All →</button>
          </div>
          <div className="space-y-3">
            {ownerViolations.length === 0 ? (
              <div className="text-center py-8 text-slate-400">
                <CheckCircle size={24} className="mx-auto mb-2 text-emerald-300" />
                <p className="text-sm">No violations recorded</p>
              </div>
            ) : (
              ownerViolations.map((v, i) => (
                <div key={i} className="flex items-center justify-between p-4 bg-red-50/50 rounded-xl border border-red-100">
                  <div className="flex items-center gap-3">
                    <ShieldAlert size={16} className="text-red-500" />
                    <div>
                      <p className="font-bold text-slate-800 text-sm">{v.violation_type?.replace(/_/g, ' ') || 'Violation'}</p>
                      <p className="text-[10px] text-slate-400">
                        {v.facility_name || 'Unknown'} · PKR {v.penalty_amount || 0}
                      </p>
                    </div>
                  </div>
                  <Badge text={v.severity_level || 'High'} className={getSeverityStyle(v.severity_level || 'High')} />
                </div>
              ))
            )}
          </div>
        </div>

        {isOwnerOrManager ? (
          <div className="bg-gradient-to-br from-emerald-800 to-emerald-900 p-6 rounded-2xl text-white">
            <h3 className="font-black text-lg mb-4">Quick Actions</h3>
            <div className="grid grid-cols-2 gap-4">
              <button onClick={() => onNavigate('violations')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
                <ShieldAlert size={24} className="mx-auto mb-2 text-red-400" />
                <p className="text-xs font-bold">My Violations</p>
              </button>
              <button onClick={() => onNavigate('historical')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
                <History size={24} className="mx-auto mb-2 text-blue-400" />
                <p className="text-xs font-bold">Historical Data</p>
              </button>
              {role === 'facility_owner' && (
                <button onClick={() => onNavigate('managers')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
                  <UserPlus size={24} className="mx-auto mb-2 text-yellow-400" />
                  <p className="text-xs font-bold">Managers</p>
                </button>
              )}
            </div>
          </div>
        ) : (
          <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
            <h3 className="font-black text-slate-800 mb-4">Facility Overview</h3>
            <div className="space-y-3">
              {(Array.isArray(facilities) ? facilities : []).slice(0, 5).map((f, i) => (
                <div key={i} className="flex items-center justify-between p-3 bg-slate-50 rounded-xl">
                  <div className="flex items-center gap-2">
                    <MapPin size={14} className="text-slate-400" />
                    <p className="font-bold text-slate-700 text-sm">{f.name || 'Unknown'}</p>
                  </div>
                  <Badge text={f.status || 'Active'} className={f.status === 'Active' ? 'bg-emerald-100 text-emerald-600' : 'bg-yellow-100 text-yellow-600'} />
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}