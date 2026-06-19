import { useState, useEffect, useCallback } from 'react';
import { Eye, Download, CheckCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getTelemetryData } from '../api/telemetry';
import { Badge } from '../components/ui/Badge';
import { Pagination } from '../components/ui/Pagination';
import { getAqiColor } from '../utils/styles';
import { getRolePermissions } from '../utils/permissions';

export default function HistoricalDataPage({ showToast }) {
  const { authToken, user } = useAuth();
  const [telemetryData, setTelemetryData] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, pageSize: 20, total: 0, totalPages: 0 });
  const [isLoading, setIsLoading] = useState(false);
  const isReadOnly = user?.role === 'facility_owner' || user?.role === 'facility_manager';
  const maxDays = getRolePermissions(user?.role).maxHistoricalDays;

  const fetchData = useCallback(async (page = 1, pageSize = 20) => {
    if (!authToken) return;
    setIsLoading(true);
    try {
      const res = await getTelemetryData(authToken, { page, pageSize });
      setTelemetryData(res.results || []);
      setPagination({
        page: res.page || page,
        pageSize: res.page_size || pageSize,
        total: res.total || 0,
        totalPages: res.total_pages || Math.ceil((res.total || 0) / pageSize)
      });
    } catch (err) {
      console.error('Error fetching historical data:', err);
      showToast?.('Failed to load historical data', 'error');
      setTelemetryData([]);
    } finally {
      setIsLoading(false);
    }
  }, [authToken]);

  useEffect(() => { fetchData(); }, [fetchData]);

  const goToPage = (page) => fetchData(page, pagination.pageSize);
  const changePageSize = (pageSize) => fetchData(1, pageSize);

  return (
    <div className="space-y-4 sm:space-y-6">
      {isReadOnly && (
        <div className="bg-blue-50 border border-blue-200 p-4 rounded-2xl flex items-center gap-3">
          <Eye size={18} className="text-blue-500 flex-shrink-0" />
          <div className="flex-1">
            <p className="text-sm font-bold text-blue-800">Read-Only Access</p>
            <p className="text-xs text-blue-600">
              You can view historical data but cannot modify records.
              {maxDays && ` Showing last ${maxDays} days only.`}
            </p>
          </div>
          <Badge text="View Only" className="bg-blue-100 text-blue-600" />
        </div>
      )}

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-black text-slate-800">Historical Log Archive</h1>
          <p className="text-slate-400 text-sm mt-0.5">Complete sensor reading history with compliance status</p>
        </div>
        <div className="flex items-center gap-3">
          <button className="flex items-center gap-2 text-sm text-slate-500 border border-slate-200 rounded-xl px-4 py-2 hover:bg-slate-50 transition-colors">
            <Download size={15} /> Export CSV
          </button>
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
        {/* Desktop Table View - Hidden on mobile */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left min-w-[700px]">
            <thead className="bg-slate-50 border-b border-slate-100">
              <tr>
                {['Timestamp', 'PM1.0', 'PM2.5', 'PM10', 'CO (ppm)', 'NO₂ (ppb)', 'NH₃ (ppm)', 'AQI', 'IQ-Air', 'Compliance'].map(h => (
                  <th key={h} className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {isLoading ? (
                <tr><td colSpan={10} className="px-5 py-12 text-center text-slate-400">
                  <p className="font-bold">Loading...</p>
                </td></tr>
              ) : telemetryData.length > 0 ? telemetryData.map((row, i) => {
                const aqi = row.aqi || 0;
                const style = getAqiColor(aqi);
                return (
                  <tr key={i} className="hover:bg-slate-50/50 transition-colors">
                    <td className="px-5 py-4 text-sm text-slate-600">{row.timestamp ? new Date(row.timestamp).toLocaleString() : 'N/A'}</td>
                    <td className="px-5 py-4 font-bold text-slate-700">{(row.pm1_0 || 0).toFixed(1)}</td>
                    <td className="px-5 py-4 font-bold text-slate-700">{(row.pm25 || 0).toFixed(1)}</td>
                    <td className="px-5 py-4 font-bold text-slate-700">{(row.pm10 || 0).toFixed(1)}</td>
                    <td className="px-5 py-4 text-sm text-slate-600">{(row.mq7_co ?? 0).toFixed(2)}</td>
                    <td className="px-5 py-4 text-sm text-slate-600">{(row.mq135_no2 || 0).toFixed(1)}</td>
                    <td className="px-5 py-4 text-sm text-slate-600">{(row.mq135_nh3 || 0).toFixed(2)}</td>
                    <td className="px-5 py-4">
                      <Badge text={aqi.toString()} className={`${style.bg} ${style.text}`} />
                    </td>
                    <td className="px-5 py-4">
                      {row.iqair_aqi ? (
                        <Badge text={row.iqair_aqi.toString()} className="bg-purple-100 text-purple-700" />
                      ) : (
                        <span className="text-xs text-slate-300">—</span>
                      )}
                    </td>
                    <td className="px-5 py-4">
                      {(() => {
                        const compliance = row.peqs_compliance;
                        let complianceStatus = 'Unknown';
                        let badgeClass = 'bg-slate-100 text-slate-600';
                        
                        if (compliance && Object.keys(compliance).length > 0) {
                          const allCompliant = Object.values(compliance).every(status => status === 'compliant');
                          const hasViolation = Object.values(compliance).some(status => status === 'violation' || status === 'exceeded');
                          
                          if (allCompliant) {
                            complianceStatus = 'Compliant';
                            badgeClass = 'bg-emerald-100 text-emerald-600';
                          } else if (hasViolation) {
                            complianceStatus = 'Violation';
                            badgeClass = 'bg-red-100 text-red-600';
                          } else {
                            complianceStatus = 'Partial';
                            badgeClass = 'bg-yellow-100 text-yellow-600';
                          }
                        }
                        
                        return <Badge text={complianceStatus} className={badgeClass} />;
                      })()}
                    </td>
                  </tr>
                );
              }) : (
                <tr><td colSpan={10} className="px-5 py-12 text-center text-slate-400">
                  <CheckCircle size={32} className="mx-auto mb-3 text-slate-300" />
                  <p className="font-bold">No historical data available</p>
                </td></tr>
              )}
            </tbody>
          </table>
        </div>
      
        {/* Mobile Card View - Hidden on desktop */}
        <div className="md:hidden divide-y divide-slate-100">
          {isLoading ? (
            <div className="px-5 py-12 text-center text-slate-400">
              <p className="font-bold">Loading...</p>
            </div>
          ) : telemetryData.length > 0 ? telemetryData.map((row, i) => {
            const aqi = row.aqi || 0;
            const style = getAqiColor(aqi);
            return (
              <div key={i} className="p-4 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-slate-600 truncate">
                      {row.timestamp ? new Date(row.timestamp).toLocaleString() : 'N/A'}
                    </p>
                  </div>
                  <Badge text={aqi.toString()} className={`${style.bg} ${style.text}`} />
                </div>
                
                {/* IQ-Air badge */}
                {row.iqair_aqi && (
                  <div className="flex items-center justify-end">
                    <Badge text={`IQ-Air ${row.iqair_aqi}`} className="bg-purple-100 text-purple-700" />
                  </div>
                )}

                <div className="grid grid-cols-3 gap-3 pt-2 border-t border-slate-100">
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">PM1.0</p>
                    <p className="text-sm font-bold text-slate-700 mt-0.5">{(row.pm1_0 || 0).toFixed(1)} µg</p>
                  </div>
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">PM2.5</p>
                    <p className="text-sm font-bold text-slate-700 mt-0.5">{(row.pm25 || 0).toFixed(1)} µg</p>
                  </div>
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">PM10</p>
                    <p className="text-sm font-bold text-slate-700 mt-0.5">{(row.pm10 || 0).toFixed(1)} µg</p>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-3 pt-2 border-t border-slate-100">
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">CO</p>
                    <p className="text-sm text-slate-600 mt-0.5">{(row.mq7_co ?? 0).toFixed(2)} ppm</p>
                  </div>
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">NO₂</p>
                    <p className="text-sm text-slate-600 mt-0.5">{(row.mq135_no2 || 0).toFixed(1)} ppb</p>
                  </div>
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">NH₃</p>
                    <p className="text-sm text-slate-600 mt-0.5">{(row.mq135_nh3 || 0).toFixed(2)} ppm</p>
                  </div>
                </div>

                <div className="pt-2 border-t border-slate-100">
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider mb-1">Compliance</p>
                  {(() => {
                    const compliance = row.peqs_compliance;
                    let complianceStatus = 'Unknown';
                    let badgeClass = 'bg-slate-100 text-slate-600';
                          
                    if (compliance && Object.keys(compliance).length > 0) {
                      const allCompliant = Object.values(compliance).every(status => status === 'compliant');
                      const hasViolation = Object.values(compliance).some(status => status === 'violation' || status === 'exceeded');
                            
                      if (allCompliant) {
                        complianceStatus = 'Compliant';
                        badgeClass = 'bg-emerald-100 text-emerald-600';
                      } else if (hasViolation) {
                        complianceStatus = 'Violation';
                        badgeClass = 'bg-red-100 text-red-600';
                      } else {
                        complianceStatus = 'Partial';
                        badgeClass = 'bg-yellow-100 text-yellow-600';
                      }
                    }
                          
                    return <Badge text={complianceStatus} className={badgeClass} />;
                  })()}
                </div>
              </div>
            );
          }) : (
            <div className="px-5 py-12 text-center text-slate-400">
              <CheckCircle size={32} className="mx-auto mb-3 text-slate-300" />
              <p className="font-bold">No historical data available</p>
            </div>
          )}
        </div>
      </div>

      {/* Pagination */}
      <Pagination
        pagination={pagination}
        onPageChange={goToPage}
        onPageSizeChange={changePageSize}
      />
    </div>
  );
}