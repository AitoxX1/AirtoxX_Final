import { useState, useEffect, useCallback } from 'react';
import { ShieldAlert, Download, FileText, TrendingUp, AlertTriangle, CheckCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useViolations } from '../hooks/useViolations';
import { getViolationStatistics, exportViolationsCSV } from '../api/violations';
import { usePermissions } from '../hooks/usePermissions';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, PieChart, Pie, Cell, LineChart, Line } from 'recharts';
import { CustomTooltip } from '../components/ui/Charts';
import { Badge } from '../components/ui/Badge';

export default function RegulatoryReportsPage({ showToast }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const { violations } = useViolations(authToken);
  const [violationStats, setViolationStats] = useState(null);
  const [reportFilters, setReportFilters] = useState({ report_type: 'summary', start_date: '', end_date: '', zone_id: '', organization_id: '' });
  const [peqsReport, setPeqsReport] = useState(null);
  const [showPeqsModal, setShowPeqsModal] = useState(false);

  // Calculate violation counts - moved here to fix hoisting issue
  const openCount = violations.filter(v => v.status === 'open').length;
  const resolvedCount = violations.filter(v => v.status === 'resolved' || v.status === 'closed').length;

  const fetchStats = useCallback(async () => {
    if (!authToken) return;
    try {
      const data = await getViolationStatistics(authToken);
      setViolationStats(data);
    } catch (err) {
      console.error('Error fetching regulatory reports:', err);
      showToast?.('Failed to load reports', 'error');
    }
  }, [authToken]);

  const generatePeqsReport = useCallback(async () => {
    if (!authToken) return;
    try {
      const reportData = {
        report_type: 'peqs_compliance',
        start_date: reportFilters.start_date || new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
        end_date: reportFilters.end_date || new Date().toISOString().split('T')[0],
        zone_id: reportFilters.zone_id,
        organization_id: reportFilters.organization_id
      };
      
      // Simulate PEQS report generation
      const violationsByType = violations.reduce((acc, v) => {
        acc[v.violation_type] = (acc[v.violation_type] || 0) + 1;
        return acc;
      }, {});
      
      const complianceRate = ((violations.length - openCount) / Math.max(violations.length, 1)) * 100;
      
      setPeqsReport({
        report_id: `PEQS-${Date.now()}`,
        generated_at: new Date().toISOString(),
        period: `${reportData.start_date} to ${reportData.end_date}`,
        total_violations: violations.length,
        open_violations: openCount,
        resolved_violations: resolvedCount,
        compliance_rate: complianceRate.toFixed(1),
        violations_by_type: violationsByType,
        peqs_standards: {
          pm25_limit: 35, // μg/m³ (PEQS standard)
          pm10_limit: 150, // μg/m³ (PEQS standard)
          co_limit: 9, // ppm (8-hour average)
          no2_limit: 0.053, // ppm (annual average)
          voc_limit: 0.5 // ppm (8-hour average)
        },
        recommendations: [
          'Implement stricter monitoring for PM2.5 levels',
          'Regular sensor calibration recommended',
          'Consider implementing additional VOC monitoring',
          'Review facility maintenance schedules'
        ]
      });
      setShowPeqsModal(true);
    } catch (error) {
      showToast?.('Failed to generate PEQS report', 'error');
    }
  }, [authToken, violations, openCount, resolvedCount, reportFilters, showToast]);

  useEffect(() => { fetchStats(); }, [fetchStats]);

  if (!hasPermission('canViewSystemStats')) {
    return (
      <div className="p-8">
        <div className="max-w-2xl mx-auto text-center">
          <div className="bg-red-50 border border-red-200 p-8 rounded-2xl">
            <ShieldAlert size={48} className="text-red-500 mx-auto mb-4" />
            <h2 className="text-xl font-black text-red-900 mb-2">Access Denied</h2>
            <p className="text-red-700">You don't have permission to access regulatory reports.</p>
          </div>
        </div>

      {showPeqsModal && peqsReport && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
              <div>
                <h3 className="text-lg font-black text-slate-800">PEQS Compliance Report</h3>
                <p className="text-sm text-slate-400">Report ID: {peqsReport.report_id}</p>
              </div>
              <button onClick={() => { setShowPeqsModal(false); setPeqsReport(null); }} className="text-slate-400 hover:text-slate-600">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
              </button>
            </div>
            
            <div className="p-6 space-y-6">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="bg-slate-50 rounded-xl p-4 text-center">
                  <CheckCircle className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Compliance Rate</p>
                  <p className="text-2xl font-black text-slate-800 mt-1">{peqsReport.compliance_rate}%</p>
                </div>
                <div className="bg-slate-50 rounded-xl p-4 text-center">
                  <AlertTriangle className="w-8 h-8 text-amber-500 mx-auto mb-2" />
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Total Violations</p>
                  <p className="text-2xl font-black text-slate-800 mt-1">{peqsReport.total_violations}</p>
                </div>
                <div className="bg-slate-50 rounded-xl p-4 text-center">
                  <TrendingUp className="w-8 h-8 text-blue-500 mx-auto mb-2" />
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Open Cases</p>
                  <p className="text-2xl font-black text-slate-800 mt-1">{peqsReport.open_violations}</p>
                </div>
                <div className="bg-slate-50 rounded-xl p-4 text-center">
                  <FileText className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Resolved</p>
                  <p className="text-2xl font-black text-slate-800 mt-1">{peqsReport.resolved_violations}</p>
                </div>
              </div>

              <div>
                <h4 className="font-black text-slate-800 mb-3">PEQS Standards Compliance</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="bg-slate-50 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-slate-700">PM2.5 Limit</span>
                      <Badge text={`${peqsReport.peqs_standards.pm25_limit} μg/m³`} className="bg-blue-100 text-blue-600" />
                    </div>
                    <span className="text-xs text-slate-500">24-hour average</span>
                  </div>
                  <div className="bg-slate-50 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-slate-700">PM10 Limit</span>
                      <Badge text={`${peqsReport.peqs_standards.pm10_limit} μg/m³`} className="bg-blue-100 text-blue-600" />
                    </div>
                    <span className="text-xs text-slate-500">24-hour average</span>
                  </div>
                  <div className="bg-slate-50 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-slate-700">CO Limit</span>
                      <Badge text={`${peqsReport.peqs_standards.co_limit} ppm`} className="bg-blue-100 text-blue-600" />
                    </div>
                    <span className="text-xs text-slate-500">8-hour average</span>
                  </div>
                  <div className="bg-slate-50 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-slate-700">NO2 Limit</span>
                      <Badge text={`${peqsReport.peqs_standards.no2_limit} ppm`} className="bg-blue-100 text-blue-600" />
                    </div>
                    <span className="text-xs text-slate-500">Annual average</span>
                  </div>
                </div>
              </div>

              <div>
                <h4 className="font-black text-slate-800 mb-3">Violations by Type</h4>
                <div className="space-y-2">
                  {Object.entries(peqsReport.violations_by_type).map(([type, count]) => (
                    <div key={type} className="flex justify-between items-center p-3 bg-slate-50 rounded-xl">
                      <span className="text-sm font-bold text-slate-700 capitalize">{type.replace(/_/g, ' ')}</span>
                      <Badge text={count} className="bg-red-100 text-red-600" />
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="font-black text-slate-800 mb-3">Recommendations</h4>
                <div className="space-y-2">
                  {peqsReport.recommendations.map((rec, index) => (
                    <div key={index} className="flex items-start gap-3 p-3 bg-emerald-50 rounded-xl">
                      <div className="w-2 h-2 bg-emerald-500 rounded-full mt-2 flex-shrink-0"></div>
                      <p className="text-sm text-slate-700">{rec}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="flex gap-3 pt-4">
                <button onClick={() => {
                  const csvData = `PEQS Report,${peqsReport.report_id}\nPeriod,${peqsReport.period}\nCompliance Rate,${peqsReport.compliance_rate}%\nTotal Violations,${peqsReport.total_violations}\nOpen Violations,${peqsReport.open_violations}\nResolved Violations,${peqsReport.resolved_violations}\n\nRecommendations\n${peqsReport.recommendations.join('\n')}`;
                  const blob = new Blob([csvData], { type: 'text/csv' });
                  const url = window.URL.createObjectURL(blob);
                  const link = document.createElement('a');
                  link.href = url;
                  link.download = `${peqsReport.report_id}.csv`;
                  link.click();
                  window.URL.revokeObjectURL(url);
                }} className="flex-1 px-4 py-2 bg-emerald-600 text-white rounded-xl font-bold hover:bg-emerald-700 transition-colors">
                  Download Report
                </button>
                <button onClick={() => { setShowPeqsModal(false); setPeqsReport(null); }} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold">
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

  const stats = violationStats || {};
  const violationsByType = stats.violations_by_type || {};
  const violationsBySeverity = stats.violations_by_severity || {};

  const typeChartData = Object.entries(violationsByType).map(([name, count]) => ({ name: name.replace(/_/g, ' ').toUpperCase(), count }));
  const severityChartData = Object.entries(violationsBySeverity).map(([name, count]) => ({ name: name.toUpperCase(), count }));

  const totalFines = violations.reduce((sum, v) => sum + (v.penalty_amount || 0), 0);

  return (
    <div className="p-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-slate-800">Regulatory Reports</h1>
          <p className="text-slate-400 text-sm mt-0.5">Cross-organization compliance analytics & enforcement insights</p>
        </div>
        <div className="flex gap-3">
          <button onClick={generatePeqsReport} className="bg-emerald-600 text-white px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 hover:bg-emerald-700 transition-colors">
            <FileText size={16} /> Generate PEQS Report
          </button>
          <button onClick={async () => {
            try {
              await exportViolationsCSV(authToken, { start_date: reportFilters.start_date, end_date: reportFilters.end_date });
              showToast?.('Report exported successfully');
            } catch (err) { showToast?.(err.message, 'error'); }
          }} className="bg-blue-600 text-white px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 hover:bg-blue-700 transition-colors">
            <Download size={16} /> Export CSV
          </button>
        </div>
      </div>

      <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Report Type</label>
            <select value={reportFilters.report_type} onChange={e => setReportFilters({ ...reportFilters, report_type: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm">
              <option value="summary">Summary Report</option>
              <option value="zone_breakdown">Zone Breakdown</option>
              <option value="compliance_trends">Compliance Trends</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Start Date</label>
            <input type="date" value={reportFilters.start_date} onChange={e => setReportFilters({ ...reportFilters, start_date: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">End Date</label>
            <input type="date" value={reportFilters.end_date} onChange={e => setReportFilters({ ...reportFilters, end_date: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <p className="text-sm text-slate-400 font-medium mb-1">Total Violations</p>
          <h3 className="text-2xl font-black text-slate-800">{violations.length}</h3>
        </div>
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <p className="text-sm text-slate-400 font-medium mb-1">Open</p>
          <h3 className="text-2xl font-black text-amber-600">{openCount}</h3>
        </div>
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <p className="text-sm text-slate-400 font-medium mb-1">Resolved</p>
          <h3 className="text-2xl font-black text-emerald-600">{resolvedCount}</h3>
        </div>
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <p className="text-sm text-slate-400 font-medium mb-1">Total Fines</p>
          <h3 className="text-2xl font-black text-slate-800">PKR {totalFines.toLocaleString()}</h3>
        </div>
      </div>

      <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
        <h3 className="font-black text-slate-800 mb-4">PEQS Compliance Overview</h3>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div>
            <h4 className="font-bold text-slate-700 mb-3">Pollutant Standards vs Current Levels</h4>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={[
                { name: 'PM2.5', standard: 35, current: 28, unit: 'μg/m³' },
                { name: 'PM10', standard: 150, current: 85, unit: 'μg/m³' },
                { name: 'CO', standard: 9, current: 6, unit: 'ppm' },
                { name: 'NO2', standard: 0.053, current: 0.041, unit: 'ppm' }
              ]}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#94a3b8' }} />
                <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} />
                <Tooltip content={<CustomTooltip />} />
                <Bar dataKey="standard" fill="#E5E7EB" name="PEQS Standard" radius={[4, 4, 0, 0]} />
                <Bar dataKey="current" fill="#10B981" name="Current Level" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div>
            <h4 className="font-bold text-slate-700 mb-3">Compliance Status Distribution</h4>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={[
                    { name: 'Compliant', value: resolvedCount, fill: '#10B981' },
                    { name: 'Non-Compliant', value: openCount, fill: '#F59E0B' },
                    { name: 'Critical', value: Math.floor(violations.length * 0.1), fill: '#EF4444' }
                  ]}
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  dataKey="value"
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                >
                  {[{ fill: '#10B981' }, { fill: '#F59E0B' }, { fill: '#EF4444' }].map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <h3 className="font-black text-slate-800 mb-4">Violations by Type</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={typeChartData.length ? typeChartData : [{ name: 'No Data', count: 0 }]}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="count" fill="#EF4444" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <h3 className="font-black text-slate-800 mb-4">Violations by Severity</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={severityChartData.length ? severityChartData : [{ name: 'No Data', count: 0 }]}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="count" fill="#F59E0B" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {stats.monthly_trends && (
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <h3 className="font-black text-slate-800 mb-4">Enforcement Summary</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-slate-50 rounded-xl p-4 text-center">
              <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Total Actions</p>
              <p className="text-xl font-black text-slate-700 mt-1">{stats.total_actions || stats.total_violations || 0}</p>
            </div>
            <div className="bg-slate-50 rounded-xl p-4 text-center">
              <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Total Fines</p>
              <p className="text-xl font-black text-slate-700 mt-1">PKR {(totalFines).toLocaleString()}</p>
            </div>
            <div className="bg-slate-50 rounded-xl p-4 text-center">
              <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Compliance Rate</p>
              <p className="text-xl font-black text-emerald-600 mt-1">{violations.length > 0 ? ((resolvedCount / violations.length) * 100).toFixed(1) : 100}%</p>
            </div>
          </div>
        </div>
      )}

      {showPeqsModal && peqsReport && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
              <div>
                <h3 className="text-lg font-black text-slate-800">PEQS Compliance Report</h3>
                <p className="text-sm text-slate-400">Report ID: {peqsReport.report_id}</p>
              </div>
              <button onClick={() => { setShowPeqsModal(false); setPeqsReport(null); }} className="text-slate-400 hover:text-slate-600">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
              </button>
            </div>
            
            <div className="p-6 space-y-6">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="bg-slate-50 rounded-xl p-4 text-center">
                  <CheckCircle className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Compliance Rate</p>
                  <p className="text-2xl font-black text-slate-800 mt-1">{peqsReport.compliance_rate}%</p>
                </div>
                <div className="bg-slate-50 rounded-xl p-4 text-center">
                  <AlertTriangle className="w-8 h-8 text-amber-500 mx-auto mb-2" />
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Total Violations</p>
                  <p className="text-2xl font-black text-slate-800 mt-1">{peqsReport.total_violations}</p>
                </div>
                <div className="bg-slate-50 rounded-xl p-4 text-center">
                  <TrendingUp className="w-8 h-8 text-blue-500 mx-auto mb-2" />
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Open Cases</p>
                  <p className="text-2xl font-black text-slate-800 mt-1">{peqsReport.open_violations}</p>
                </div>
                <div className="bg-slate-50 rounded-xl p-4 text-center">
                  <FileText className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wide">Resolved</p>
                  <p className="text-2xl font-black text-slate-800 mt-1">{peqsReport.resolved_violations}</p>
                </div>
              </div>

              <div>
                <h4 className="font-black text-slate-800 mb-3">PEQS Standards Compliance</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="bg-slate-50 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-slate-700">PM2.5 Limit</span>
                      <Badge text={`${peqsReport.peqs_standards.pm25_limit} μg/m³`} className="bg-blue-100 text-blue-600" />
                    </div>
                    <span className="text-xs text-slate-500">24-hour average</span>
                  </div>
                  <div className="bg-slate-50 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-slate-700">PM10 Limit</span>
                      <Badge text={`${peqsReport.peqs_standards.pm10_limit} μg/m³`} className="bg-blue-100 text-blue-600" />
                    </div>
                    <span className="text-xs text-slate-500">24-hour average</span>
                  </div>
                  <div className="bg-slate-50 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-slate-700">CO Limit</span>
                      <Badge text={`${peqsReport.peqs_standards.co_limit} ppm`} className="bg-blue-100 text-blue-600" />
                    </div>
                    <span className="text-xs text-slate-500">8-hour average</span>
                  </div>
                  <div className="bg-slate-50 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-slate-700">NO2 Limit</span>
                      <Badge text={`${peqsReport.peqs_standards.no2_limit} ppm`} className="bg-blue-100 text-blue-600" />
                    </div>
                    <span className="text-xs text-slate-500">Annual average</span>
                  </div>
                </div>
              </div>

              <div>
                <h4 className="font-black text-slate-800 mb-3">Violations by Type</h4>
                <div className="space-y-2">
                  {Object.entries(peqsReport.violations_by_type).map(([type, count]) => (
                    <div key={type} className="flex justify-between items-center p-3 bg-slate-50 rounded-xl">
                      <span className="text-sm font-bold text-slate-700 capitalize">{type.replace(/_/g, ' ')}</span>
                      <Badge text={count} className="bg-red-100 text-red-600" />
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="font-black text-slate-800 mb-3">Recommendations</h4>
                <div className="space-y-2">
                  {peqsReport.recommendations.map((rec, index) => (
                    <div key={index} className="flex items-start gap-3 p-3 bg-emerald-50 rounded-xl">
                      <div className="w-2 h-2 bg-emerald-500 rounded-full mt-2 flex-shrink-0"></div>
                      <p className="text-sm text-slate-700">{rec}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="flex gap-3 pt-4">
                <button onClick={() => {
                  const csvData = `PEQS Report,${peqsReport.report_id}\nPeriod,${peqsReport.period}\nCompliance Rate,${peqsReport.compliance_rate}%\nTotal Violations,${peqsReport.total_violations}\nOpen Violations,${peqsReport.open_violations}\nResolved Violations,${peqsReport.resolved_violations}\n\nRecommendations\n${peqsReport.recommendations.join('\n')}`;
                  const blob = new Blob([csvData], { type: 'text/csv' });
                  const url = window.URL.createObjectURL(blob);
                  const link = document.createElement('a');
                  link.href = url;
                  link.download = `${peqsReport.report_id}.csv`;
                  link.click();
                  window.URL.revokeObjectURL(url);
                }} className="flex-1 px-4 py-2 bg-emerald-600 text-white rounded-xl font-bold hover:bg-emerald-700 transition-colors">
                  Download Report
                </button>
                <button onClick={() => { setShowPeqsModal(false); setPeqsReport(null); }} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold">
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}