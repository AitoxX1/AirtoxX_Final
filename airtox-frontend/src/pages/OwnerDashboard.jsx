import { useState, useEffect, useCallback } from 'react';
import { Wind, Cpu, AlertTriangle, TrendingUp, Eye, ShieldAlert, History, UserPlus, Gavel, CheckCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useViolations } from '../hooks/useViolations';
import { getFacilities } from '../api/facilities';
import { getTelemetryData, getDashboardStats, predictAQIFuzzy } from '../api/telemetry';
import { StatCard } from '../components/ui/StatCard';
import { Badge } from '../components/ui/Badge';
import { getAqiColor, getSeverityStyle } from '../utils/styles';
import { ResponsiveContainer, AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { CustomTooltip } from '../components/ui/Charts';

export default function OwnerDashboardPage({ onNavigate }) {
  const { authToken, user } = useAuth();
  const { violations } = useViolations(authToken);
  const [facilities, setFacilities] = useState([]);
  const [telemetryData, setTelemetryData] = useState([]);
  const [dashboardStats, setDashboardStats] = useState({});
  const [fuzzyPrediction, setFuzzyPrediction] = useState(null);
  const [fuzzyLoading, setFuzzyLoading] = useState(false);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    if (!authToken) return;
    setLoading(true);
    try {
      const [f, t, s] = await Promise.all([
        getFacilities(authToken),
        getTelemetryData(authToken),
        getDashboardStats(authToken),
      ]);
      setFacilities(f.data || f.results || f || []);
      setTelemetryData(Array.isArray(t.data) ? t.data : t.results || t || []);
      setDashboardStats(s);
    } catch (err) {
      console.error('Error fetching owner dashboard data:', err);
      setTelemetryData([]);
    } finally { setLoading(false); }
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

  const facilityList = facilities.length > 0 ? facilities : [{ name: 'Your Facility', zone: 'Industrial Zone' }];
  const ownerFacilityNames = facilityList.map(f => f.name);
  const ownerViolations = violations.filter(v => ownerFacilityNames.includes(v.facility_name));
  const ownerSensors = facilityList.flatMap(f => (f.sensors && Array.isArray(f.sensors)) ? f.sensors : []);
  const latestAqi = dashboardStats?.data?.summary?.avg_pm25 || 0;
  const aqiStyle = getAqiColor(latestAqi);
  const pendingCount = ownerViolations.filter(v => v.status === 'open' || v.status === 'under_review').length;
  const totalFines = ownerViolations.reduce((sum, v) => sum + (v.penalty_amount || 0), 0);
  const latestTemperature = dashboardStats?.data?.summary?.latest_temperature || 0;
  const latestHumidity = dashboardStats?.data?.summary?.latest_humidity || 0;

  const chartData = (Array.isArray(telemetryData) ? telemetryData : []).slice(0, 12).map((r, i) => ({
    time: r.timestamp ? new Date(r.timestamp).toLocaleTimeString() : `T${i}`,
    aqi: r.aqi || 0,
    pm25: r.pm25 || 0,
  })).reverse();

  return (
    <div className="p-8 space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-slate-800">My Facilities</h1>
          <p className="text-slate-400 text-sm mt-0.5">{facilityList.length} {facilityList.length === 1 ? 'facility' : 'facilities'} monitored - {facilityList.map(f => f.name).join(', ')}</p>
        </div>
        <div className="flex items-center gap-3">
          <Badge text="Read-Only Access" className="bg-blue-100 text-blue-600" />
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard label="Current AQI" value={latestAqi} icon={Wind} color={aqiStyle.text} bg={aqiStyle.bg} trend={latestAqi > 100 ? 'up' : 'down'} trendVal={aqiStyle.label} />
        <StatCard label="Assigned Devices" value={dashboardStats?.data?.summary?.active_devices || 0} icon={Cpu} color="text-blue-600" bg="bg-blue-50" />
        <StatCard label="Pending Violations" value={pendingCount} icon={AlertTriangle} color="text-orange-600" bg="bg-orange-50" />
        <StatCard label="Total Fines (PKR)" value={totalFines.toLocaleString()} icon={TrendingUp} color="text-red-600" bg="bg-red-50" />
      </div>

      {/* Row 2: Environmental readings */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard label="Temperature" value={`${latestTemperature.toFixed(1)}°C`} icon={History} color="text-teal-600" bg="bg-teal-50" />
        <StatCard label="Humidity" value={`${latestHumidity.toFixed(1)}%`} icon={History} color="text-cyan-600" bg="bg-cyan-50" />
      </div>

      <div className="bg-blue-50 border border-blue-200 p-4 rounded-2xl flex items-center gap-3">
        <Eye size={18} className="text-blue-500 flex-shrink-0" />
        <div>
          <p className="text-sm font-bold text-blue-800">Read-Only Mode</p>
          <p className="text-xs text-blue-600">You can view your facility data, violations, and historical readings. For changes or appeals, contact your EPA representative.</p>
        </div>
      </div>

      <div>
        <h2 className="text-base font-black text-slate-800 mb-4">Sensor Network Status</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {ownerSensors.length === 0 ? (
            <div className="col-span-full bg-white p-8 rounded-2xl border border-slate-100 text-center">
              <Cpu size={32} className="mx-auto mb-3 text-slate-300" />
              <p className="text-slate-400 font-bold">No sensors registered</p>
            </div>
          ) : (
            ownerSensors.map((sensor, i) => (
              <div key={i} className="bg-white p-5 rounded-2xl border border-slate-100 shadow-sm">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <p className="font-bold text-slate-800 text-sm font-mono">{sensor.id || sensor.node_id || `SN-${i + 1}`}</p>
                    <div className={`w-2 h-2 rounded-full ${sensor.status === 'Active' || sensor.status === 'online' ? 'bg-emerald-500' : 'bg-red-500'} animate-pulse`} />
                  </div>
                  <Badge text={sensor.status || 'Unknown'} className={sensor.status === 'Active' || sensor.status === 'online' ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600'} />
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-400">Battery</span>
                    <span className="font-bold text-slate-700">{sensor.battery || sensor.battery_level || 'N/A'}%</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-400">Last Reading</span>
                    <span className="font-bold text-slate-700">{sensor.last_reading ? new Date(sensor.last_reading).toLocaleDateString() : 'N/A'}</span>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Fuzzy Logic AQI Prediction Widget */}
      {fuzzyPrediction && (
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-black text-slate-800">AI AQI Forecast (Fuzzy Logic)</h3>
              <p className="text-xs text-slate-400 mt-0.5">
                {fuzzyPrediction.facility_name} · {fuzzyPrediction.confidence_level} confidence · {fuzzyPrediction.predicted_aqi?.length || 0}h forecast
              </p>
            </div>
            <span className="text-xs bg-purple-100 text-purple-600 px-2.5 py-1 rounded-full font-bold">
              {fuzzyPrediction.method}
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
            {fuzzyPrediction.inputs && Object.entries(fuzzyPrediction.inputs).map(([key, val]) => (
              <div key={key} className="bg-slate-50 rounded-xl p-3">
                <p className="text-[10px] text-slate-400 uppercase font-bold">{key}</p>
                <p className="text-sm font-bold text-slate-700">{val}</p>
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
                  <linearGradient id="oFuzzyGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="hour" tick={{ fontSize: 9, fill: '#94a3b8' }} interval={3} />
                <YAxis tick={{ fontSize: 9, fill: '#94a3b8' }} domain={[0, 500]} />
                <Tooltip content={<CustomTooltip />} />
                <Area type="monotone" dataKey="aqi" stroke="#8B5CF6" fill="url(#oFuzzyGrad)" strokeWidth={2} />
                <Area type="monotone" dataKey="upper" stroke="#8B5CF6" strokeWidth={0} fill="#8B5CF6" fillOpacity={0.08} />
                <Area type="monotone" dataKey="lower" stroke="#8B5CF6" strokeWidth={0} fill="#8B5CF6" fillOpacity={0.08} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className="flex items-center justify-between mt-3 pt-3 border-t border-slate-100">
            <div className="flex items-center gap-3">
              <span className="text-[10px] bg-purple-100 text-purple-600 px-2 py-1 rounded-full font-bold">
                Peak: {Math.max(...(fuzzyPrediction.predicted_aqi || [0]))}
              </span>
              <span className="text-[10px] bg-emerald-100 text-emerald-600 px-2 py-1 rounded-full font-bold">
                Base: {fuzzyPrediction.base_sensor_aqi}
              </span>
            </div>
            <span className="text-[10px] text-slate-400">
              {fuzzyPrediction.sensor_timestamp ? new Date(fuzzyPrediction.sensor_timestamp).toLocaleString() : ''}
            </span>
          </div>
        </div>
      )}

      {fuzzyLoading && (
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm text-center">
          <div className="animate-pulse flex flex-col items-center gap-2">
            <div className="h-4 w-48 bg-slate-200 rounded"></div>
            <div className="h-20 w-full bg-slate-100 rounded-xl"></div>
            <p className="text-xs text-slate-400">Generating fuzzy logic AQI forecast...</p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <h3 className="font-black text-slate-800 mb-4">AQI Trend</h3>
          <ResponsiveContainer width="100%" height={250}>
            <AreaChart data={chartData.length ? chartData : [{ time: 'Now', aqi: 0, pm25: 0 }]}>
              <defs><linearGradient id="oGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#10B981" stopOpacity={0.3} /><stop offset="95%" stopColor="#10B981" stopOpacity={0} /></linearGradient></defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="time" tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="aqi" stroke="#10B981" fill="url(#oGrad)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-black text-slate-800">Recent Violations</h3>
            <button onClick={() => onNavigate('violations')} className="text-xs text-emerald-500 font-bold hover:underline">View All →</button>
          </div>
          <div className="space-y-3">
            {ownerViolations.slice(0, 3).length === 0 ? (
              <div className="text-center py-8 text-slate-400"><CheckCircle size={24} className="mx-auto mb-2 text-emerald-300" /><p className="text-sm">No violations recorded</p></div>
            ) : (
              ownerViolations.slice(0, 3).map((v, i) => (
                <div key={i} className="flex items-center justify-between p-4 bg-red-50/50 rounded-xl border border-red-100">
                  <div className="flex items-center gap-3">
                    <ShieldAlert size={16} className="text-red-500" />
                    <div>
                      <p className="font-bold text-slate-800 text-sm">{v.violation_type?.replace(/_/g, ' ') || 'Violation'}</p>
                      <p className="text-[10px] text-slate-400">{v.facility_name} · PKR {v.penalty_amount || 0}</p>
                    </div>
                  </div>
                  <Badge text={v.severity_level || 'High'} className={getSeverityStyle(v.severity_level || 'High')} />
                </div>
              ))
            )}
          </div>
        </div>
      </div>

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
          <button onClick={() => onNavigate('managers')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
            <UserPlus size={24} className="mx-auto mb-2 text-yellow-400" />
            <p className="text-xs font-bold">Managers</p>
          </button>
          <button onClick={() => onNavigate('sensors')} className="bg-white/10 hover:bg-white/20 p-4 rounded-xl text-center transition-colors">
            <Cpu size={24} className="mx-auto mb-2 text-cyan-400" />
            <p className="text-xs font-bold">Sensors</p>
          </button>
        </div>
      </div>
    </div>
  );
}