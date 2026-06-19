import { useState, useEffect, useCallback } from 'react';
import { Gavel, Calculator, CheckCircle, XCircle, ShieldAlert, TrendingUp, AlertTriangle, Download, RefreshCw, DollarSign, Clock, AlertOctagon, Settings, HelpCircle, X, Mail } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useViolations } from '../hooks/useViolations';
import { approveViolation, rejectViolation, markViolationPaid, getOverdueViolations, calculateFinePreview as apiCalcFine, exportViolationsCSV, getFineConfiguration, updateFineConfiguration } from '../api/violations';
import { StatCard } from '../components/ui/StatCard';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { Pagination } from '../components/ui/Pagination';
import { getSeverityStyle, getStatusStyle } from '../utils/styles';
import { capitalize, formatCurrency, formatDateTime } from '../utils/formatters';
import { usePermissions } from '../hooks/usePermissions';

export default function FinesPage({ showToast }) {
  const { authToken, user } = useAuth();
  const { violations, setViolations, pagination, goToPage, changePageSize } = useViolations(authToken);
  const { hasPermission } = usePermissions(user?.role);
  const [finePreview, setFinePreview] = useState(null);
  const [fineFormData, setFineFormData] = useState({
    violation_type: 'pm25_exceeded', 
    severity_level: 'minor', 
    threshold_percentage: '',
    prior_violations: ''
  });
  const [overdueData, setOverdueData] = useState({ total: 0, total_amount: 0 });
  const [selectedViolation, setSelectedViolation] = useState(null);
  const [payModal, setPayModal] = useState(null);
  const [payRef, setPayRef] = useState('');
  const [activeTooltip, setActiveTooltip] = useState(null);
  
  // Fine Configuration State
  const [fineConfig, setFineConfig] = useState(null);
  const [editingFine, setEditingFine] = useState(null);
  const [editAmount, setEditAmount] = useState('');
  const [configLoading, setConfigLoading] = useState(false);

  const fetchOverdue = useCallback(async () => {
    if (!authToken || !user?.role) return;
    // Check permission directly without hasPermission to avoid infinite loop
    const canManage = user.role === 'super_admin' || user.role === 'epa_authority';
    if (!canManage) return;
    
    try {
      const data = await getOverdueViolations(authToken);
      setOverdueData({ total: data.total || 0, total_amount: data.total_overdue_amount || 0 });
    } catch (err) {
      console.error('Error fetching overdue violations:', err);
      // showToast?.('Failed to load overdue violations', 'error');
    }
  }, [authToken, user?.role, showToast]);

  useEffect(() => { 
    if (authToken && user?.role) {
      fetchOverdue(); 
    }
  }, [authToken, user?.role]);

  // Fetch fine configuration on mount
  useEffect(() => {
    if (authToken && user?.role && (user.role === 'super_admin' || user.role === 'epa_authority')) {
      fetchFineConfig();
    }
  }, [authToken, user?.role]);

  const fetchFineConfig = async () => {
    setConfigLoading(true);
    try {
      const config = await getFineConfiguration(authToken);
      setFineConfig(config);
    } catch (err) {
      console.error('Error fetching fine config:', err);
      showToast?.('Failed to load fine configuration', 'error');
    } finally {
      setConfigLoading(false);
    }
  };

  const handleUpdateFine = async (violationType) => {
    if (!editAmount || isNaN(editAmount) || editAmount < 0) {
      showToast?.('Please enter a valid amount', 'error');
      return;
    }
    
    try {
      await updateFineConfiguration(authToken, violationType, parseFloat(editAmount));
      showToast?.(`Fine for ${violationType} updated successfully`, 'success');
      setEditingFine(null);
      setEditAmount('');
      fetchFineConfig(); // Refresh config
    } catch (err) {
      showToast?.(err.message || 'Failed to update fine', 'error');
    }
  };

  const pendingFines = violations.filter(v => {
    // Exclude paid violations from pending section
    if (v.payment_status === 'paid') return false;
    // Include only unpaid violations with these statuses
    return v.status === 'open' || 
           v.status === 'under_review' || 
           v.status === 'appealed';
  });
  const resolvedFines = violations.filter(v => v.payment_status === 'paid'); // Only show PAID violations in payment history
  const appealedCount = violations.filter(v => v.status === 'appealed').length;
  const totalPendingAmount = pendingFines.reduce((sum, v) => sum + (v.penalty_amount || 0), 0);

  const isOverdue = (v) => {
    if (v.payment_status === 'paid') return false;
    if (!v.payment_due_date) return false;
    return new Date(v.payment_due_date) < new Date();
  };

  const handleCalcFine = async () => {
    try {
      const data = {
        violation_type: fineFormData.violation_type,
        severity_level: fineFormData.severity_level,
        threshold_percentage: parseFloat(fineFormData.threshold_percentage) || 0,
        prior_violations: parseInt(fineFormData.prior_violations) || 0
      };
      const result = await apiCalcFine(authToken, data);
      setFinePreview(result);
    } catch (err) { showToast?.(err.message, 'error'); }
  };

  const handleMarkPaid = async () => {
    if (!payModal) return;
    try {
      await markViolationPaid(authToken, payModal.id, payRef);
      setViolations(prev => prev.map(v => v.id === payModal.id ? { ...v, payment_status: 'paid', status: 'resolved', payment_date: new Date().toISOString(), payment_reference: payRef } : v));
      showToast?.('Payment recorded successfully');
      setPayModal(null);
      setPayRef('');
      fetchOverdue();
    } catch (err) { showToast?.(err.message, 'error'); }
  };

  // Help tooltip content for each section
  const tooltipContent = {
    'pending-fines': 'Violations awaiting approval or payment. Includes Open, Under Review, and Appealed statuses.',
    'total-pending': 'Sum of all unpaid fine amounts across pending violations.',
    'resolved': 'Violations that have been fully paid and closed.',
    'overdue': 'Violations past their payment due date. Late fees may apply.',
    'appealed': 'Violations where the facility owner has submitted an appeal for review.',
    'fine-calculator': 'Estimate fine amounts before issuing violations. Factors: base penalty × severity × threshold × repeat offenses.',
    'pending-overdue-list': 'Detailed list of all unpaid violations with approval and payment actions.',
    'payment-history': 'Record of all completed fine payments with transaction details.'
  };

  const toggleTooltip = (key) => {
    setActiveTooltip(activeTooltip === key ? null : key);
  };

  if (!hasPermission('canManageFines')) {
    return (
      <div className="p-8">
        <div className="max-w-2xl mx-auto text-center">
          <div className="bg-red-50 border border-red-200 p-8 rounded-2xl">
            <ShieldAlert size={48} className="text-red-500 mx-auto mb-4" />
            <h2 className="text-xl font-black text-red-900 mb-2">Access Denied</h2>
            <p className="text-red-700">You don't have permission to manage fines.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4 sm:space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl sm:text-2xl font-black text-slate-800">Fine Management</h1>
          <p className="text-slate-400 text-sm mt-0.5">Calculate and manage environmental fines</p>
        </div>
        <div className="flex gap-3">
          <button onClick={() => window.location.reload()} className="flex items-center gap-2 text-sm text-slate-500 border border-slate-200 rounded-xl px-4 py-2 hover:bg-slate-50 transition-colors">
            <RefreshCw size={15} /> Refresh
          </button>
          <button onClick={() => exportViolationsCSV(authToken, { status: 'open' })} className="flex items-center gap-2 text-sm text-slate-500 border border-slate-200 rounded-xl px-4 py-2 hover:bg-slate-50 transition-colors">
            <Download size={15} /> Export
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-5 gap-5">
        <div className="relative">
          <StatCard label="Pending Fines" value={pendingFines.length} icon={Gavel} color="text-red-600" bg="bg-red-50" trend={pendingFines.length > 0 ? 'up' : 'down'} trendVal="Active" />
          <button onClick={() => toggleTooltip('pending-fines')} className="absolute top-2 right-2 text-slate-400 hover:text-red-600 transition-colors" title="What is this?">
            <HelpCircle size={14} />
          </button>
          {activeTooltip === 'pending-fines' && (
            <div className="absolute top-10 right-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-64">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['pending-fines']}
            </div>
          )}
        </div>
        <div className="relative">
          <StatCard label="Total Pending (PKR)" value={totalPendingAmount.toLocaleString()} icon={TrendingUp} color="text-orange-600" bg="bg-orange-50" />
          <button onClick={() => toggleTooltip('total-pending')} className="absolute top-2 right-2 text-slate-400 hover:text-orange-600 transition-colors" title="What is this?">
            <HelpCircle size={14} />
          </button>
          {activeTooltip === 'total-pending' && (
            <div className="absolute top-10 right-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-64">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['total-pending']}
            </div>
          )}
        </div>
        <div className="relative">
          <StatCard label="Resolved" value={resolvedFines.length} icon={CheckCircle} color="text-emerald-600" bg="bg-emerald-50" />
          <button onClick={() => toggleTooltip('resolved')} className="absolute top-2 right-2 text-slate-400 hover:text-emerald-600 transition-colors" title="What is this?">
            <HelpCircle size={14} />
          </button>
          {activeTooltip === 'resolved' && (
            <div className="absolute top-10 right-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-64">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['resolved']}
            </div>
          )}
        </div>
        <div className="relative">
          <StatCard label="Overdue" value={overdueData.total} icon={AlertOctagon} color={overdueData.total > 0 ? 'text-red-600' : 'text-slate-400'} bg={overdueData.total > 0 ? 'bg-red-50' : 'bg-slate-50'} trend={overdueData.total > 0 ? 'up' : 'down'} trendVal={overdueData.total > 0 ? `${formatCurrency(overdueData.total_amount)}` : 'None'} />
          <button onClick={() => toggleTooltip('overdue')} className="absolute top-2 right-2 text-slate-400 hover:text-red-600 transition-colors" title="What is this?">
            <HelpCircle size={14} />
          </button>
          {activeTooltip === 'overdue' && (
            <div className="absolute top-10 right-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-64">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['overdue']}
            </div>
          )}
        </div>
        <div className="relative">
          <StatCard label="Appealed" value={appealedCount} icon={AlertTriangle} color="text-purple-600" bg="bg-purple-50" />
          <button onClick={() => toggleTooltip('appealed')} className="absolute top-2 right-2 text-slate-400 hover:text-purple-600 transition-colors" title="What is this?">
            <HelpCircle size={14} />
          </button>
          {activeTooltip === 'appealed' && (
            <div className="absolute top-10 right-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-64">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['appealed']}
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm relative">
          <h3 className="font-black text-slate-800 mb-4 flex items-center gap-2">
            <Calculator size={18} className="text-emerald-500" /> 
            Fine Calculator
            <button onClick={() => toggleTooltip('fine-calculator')} className="ml-auto text-slate-400 hover:text-emerald-600 transition-colors" title="What is this?">
              <HelpCircle size={18} />
            </button>
          </h3>
          {activeTooltip === 'fine-calculator' && (
            <div className="absolute top-16 right-6 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['fine-calculator']}
            </div>
          )}
          <div className="space-y-4">
            {/* Violation Type */}
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Violation Type</label>
              <select value={fineFormData.violation_type} onChange={e => setFineFormData({ ...fineFormData, violation_type: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500">
                <option value="pm25_exceeded">PM2.5 Exceeded</option>
                <option value="pm10_exceeded">PM10 Exceeded</option>
                <option value="co_exceeded">CO Exceeded</option>
                <option value="no2_exceeded">NO2 Exceeded</option>
                <option value="voc_exceeded">VOC Exceeded</option>
                <option value="license_expired">Environmental License Expired</option>
                <option value="sensor_offline">Sensor Offline</option>
                <option value="data_tampering">Data Tampering</option>
                <option value="unauthorized_discharge">Unauthorized Discharge</option>
                <option value="other">Other Violation</option>
              </select>
            </div>
            
            {/* Severity and Threshold */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Severity</label>
                <select value={fineFormData.severity_level} onChange={e => setFineFormData({ ...fineFormData, severity_level: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500">
                  <option value="minor">Minor</option>
                  <option value="moderate">Moderate</option>
                  <option value="major">Major</option>
                  <option value="critical">Critical</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Threshold Exceedance (%)</label>
                <input type="number" value={fineFormData.threshold_percentage} onChange={e => setFineFormData({ ...fineFormData, threshold_percentage: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500" placeholder="e.g., 150" />
              </div>
            </div>
            
            {/* Prior Violations */}
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Prior Violations (Last 12 Months)</label>
              <input type="number" value={fineFormData.prior_violations} onChange={e => setFineFormData({ ...fineFormData, prior_violations: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500" placeholder="0" min="0" />
            </div>
            
            {/* Calculate Button */}
            <button onClick={handleCalcFine} className="bg-emerald-600 text-white px-5 py-2.5 rounded-xl font-bold text-sm hover:bg-emerald-700 transition-colors flex items-center gap-2 w-full justify-center">
              <Calculator size={16} /> Calculate Fine
            </button>
            
            {/* Fine Breakdown Results */}
            {finePreview && (
              <div className="bg-gradient-to-br from-emerald-50 to-slate-50 rounded-xl p-4 space-y-3 border border-emerald-100">
                <p className="font-bold text-slate-800 text-sm">Fine Calculation Breakdown</p>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-600">Base Penalty:</span>
                    <span className="font-bold text-slate-800">{formatCurrency(finePreview.base_penalty)}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-600">Severity Multiplier:</span>
                    <span className="font-bold text-slate-800">×{finePreview.severity_multiplier}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-600">Duration Multiplier:</span>
                    <span className="font-bold text-slate-800">×{finePreview.duration_multiplier}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-600">Repeat Offense Multiplier:</span>
                    <span className="font-bold text-slate-800">×{finePreview.repeat_offense_multiplier}</span>
                  </div>
                  <div className="border-t border-emerald-200 pt-2 mt-2">
                    <div className="flex justify-between items-center">
                      <span className="text-slate-800 font-black text-sm">Total Fine Amount:</span>
                      <span className="font-black text-red-600 text-lg">{formatCurrency(finePreview.penalty_amount)}</span>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-100 shadow-sm relative">
          <div className="p-6 border-b border-slate-100">
            <h3 className="font-black text-slate-800 flex items-center gap-2">
              Pending & Overdue Fines
              <button onClick={() => toggleTooltip('pending-overdue-list')} className="text-slate-400 hover:text-emerald-600 transition-colors" title="What is this?">
                <HelpCircle size={16} />
              </button>
            </h3>
            {activeTooltip === 'pending-overdue-list' && (
              <div className="absolute top-16 right-6 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50">
                <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                  <X size={14} />
                </button>
                {tooltipContent['pending-overdue-list']}
              </div>
            )}
          </div>
          {/* Desktop Table View - Hidden on mobile */}
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full min-w-[900px]">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-100">
                  {['Ticket', 'Facility', 'Type', 'Severity', 'Amount', 'Status', 'Payment', 'Actions'].map(h => (
                    <th key={h} className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest whitespace-nowrap">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {pendingFines.length === 0 ? (
                  <tr><td colSpan={8} className="px-5 py-12 text-center text-slate-400">
                    <CheckCircle size={32} className="mx-auto mb-3 text-emerald-300" />
                    <p className="font-bold">No pending fines</p>
                    <p className="text-xs mt-1">All violations have been reviewed</p>
                  </td></tr>
                ) : (
                  pendingFines.map((v, i) => {
                    const overdue = isOverdue(v);
                    return (
                      <tr key={i} className={`hover:bg-slate-50/50 transition-colors ${overdue ? 'bg-red-50/30' : ''}`}>
                        <td className="px-5 py-4 font-mono font-bold text-slate-700 text-sm">{v.ticket_number || `T-${v.id?.slice(0, 6)}`}</td>
                        <td className="px-5 py-4"><p className="font-bold text-slate-700 text-sm">{v.facility_name}</p></td>
                        <td className="px-5 py-4 text-sm text-slate-600">{capitalize(v.violation_type)}</td>
                        <td className="px-5 py-4"><Badge text={v.severity_level || 'High'} className={getSeverityStyle(v.severity_level || 'High')} /></td>
                        <td className="px-5 py-4 font-bold text-slate-700 text-sm">{formatCurrency(v.penalty_amount)}</td>
                        <td className="px-5 py-4">
                          <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold ${getStatusStyle(v.status)}`}>{capitalize(v.status)}</span>
                        </td>
                        <td className="px-5 py-4">
                          {overdue ? (
                            <span className="flex items-center gap-1 text-red-600 font-bold text-[10px]">
                              <AlertOctagon size={12} /> Overdue
                            </span>
                          ) : (
                            <span className="flex items-center gap-1 text-amber-600 font-bold text-[10px]">
                              <Clock size={12} /> {v.payment_due_date ? new Date(v.payment_due_date).toLocaleDateString() : 'N/A'}
                            </span>
                          )}
                        </td>
                        <td className="px-5 py-4">
                          <div className="flex gap-2">
                            {/* View button - always show */}
                            <button onClick={() => setSelectedViolation(v)} className="bg-slate-100 hover:bg-slate-200 text-slate-600 p-2 rounded-lg transition-colors" title="View">
                              <Gavel size={15} />
                            </button>
                            
                            {/* Approve/Reject - only for OPEN status */}
                            {v.status === 'open' && (
                              <>
                                <button onClick={async () => { await approveViolation(authToken, v.id, 'Fine approved'); setViolations(prev => prev.map(viol => viol.id === v.id ? { ...viol, status: 'under_review' } : viol)); showToast?.('Violation approved'); }} className="bg-emerald-500 hover:bg-emerald-600 text-white p-2 rounded-lg transition-colors" title="Approve">
                                  <CheckCircle size={15} />
                                </button>
                                <button onClick={async () => { await rejectViolation(authToken, v.id, 'Insufficient evidence'); setViolations(prev => prev.map(viol => viol.id === v.id ? { ...viol, status: 'closed' } : viol)); showToast?.('Violation rejected'); }} className="bg-red-50 hover:bg-red-500 hover:text-white text-red-500 p-2 rounded-lg transition-colors" title="Reject">
                                  <XCircle size={15} />
                                </button>
                              </>
                            )}
                            
                            {/* Mark as Paid - only for UNDER_REVIEW status (approved but unpaid) */}
                            {v.status === 'under_review' && v.payment_status !== 'paid' && (
                              <button onClick={() => { setPayModal(v); setPayRef(''); }} className="bg-emerald-50 hover:bg-emerald-100 text-emerald-600 p-2 rounded-lg transition-colors" title="Mark as Paid">
                                <DollarSign size={15} />
                              </button>
                            )}
                            
                            {/* No action buttons for APPEALED status - waiting for appeal decision */}
                          </div>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>

          {/* Mobile Card View - Hidden on desktop */}
          <div className="md:hidden divide-y divide-slate-100">
            {pendingFines.length === 0 ? (
              <div className="px-5 py-12 text-center text-slate-400">
                <CheckCircle size={32} className="mx-auto mb-3 text-emerald-300" />
                <p className="font-bold">No pending fines</p>
                <p className="text-xs mt-1">All violations have been reviewed</p>
              </div>
            ) : (
              pendingFines.map((v, i) => {
                const overdue = isOverdue(v);
                return (
                  <div key={i} className={`p-4 space-y-3 ${overdue ? 'bg-red-50/30' : ''}`}>
                    {/* Header with Ticket & Status */}
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <p className="font-mono font-bold text-slate-700 text-sm truncate">
                          {v.ticket_number || `T-${v.id?.slice(0, 6)}`}
                        </p>
                        <p className="font-bold text-slate-700 text-sm mt-1">{v.facility_name}</p>
                      </div>
                      <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold flex-shrink-0 ${getStatusStyle(v.status)}`}>
                        {capitalize(v.status)}
                      </span>
                    </div>

                    {/* Details Grid */}
                    <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100">
                      <div>
                        <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Type</p>
                        <p className="text-sm text-slate-600 mt-0.5">{capitalize(v.violation_type)}</p>
                      </div>
                      <div>
                        <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Severity</p>
                        <Badge text={v.severity_level || 'High'} className={getSeverityStyle(v.severity_level || 'High')} />
                      </div>
                    </div>

                    {/* Amount & Payment Status */}
                    <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100">
                      <div>
                        <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Amount</p>
                        <p className="text-sm font-bold text-slate-700 mt-0.5">{formatCurrency(v.penalty_amount)}</p>
                      </div>
                      <div>
                        <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Payment</p>
                        {overdue ? (
                          <span className="flex items-center gap-1 text-red-600 font-bold text-[10px] mt-0.5">
                            <AlertOctagon size={12} /> Overdue
                          </span>
                        ) : (
                          <span className="flex items-center gap-1 text-amber-600 font-bold text-[10px] mt-0.5">
                            <Clock size={12} /> {v.payment_due_date ? new Date(v.payment_due_date).toLocaleDateString() : 'N/A'}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Actions */}
                    <div className="flex gap-2 pt-2">
                      {/* View button - always show */}
                      <button onClick={() => setSelectedViolation(v)} className="flex-1 bg-slate-100 hover:bg-slate-200 text-slate-600 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5" title="View">
                        <Gavel size={15} /> View
                      </button>
                      
                      {/* Approve/Reject - only for OPEN status */}
                      {v.status === 'open' && (
                        <>
                          <button onClick={async () => { await approveViolation(authToken, v.id, 'Fine approved'); setViolations(prev => prev.map(viol => viol.id === v.id ? { ...viol, status: 'under_review' } : viol)); showToast?.('Violation approved'); }} className="flex-1 bg-emerald-500 hover:bg-emerald-600 text-white py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5" title="Approve">
                            <CheckCircle size={15} /> Approve
                          </button>
                          <button onClick={async () => { await rejectViolation(authToken, v.id, 'Insufficient evidence'); setViolations(prev => prev.map(viol => viol.id === v.id ? { ...viol, status: 'closed' } : viol)); showToast?.('Violation rejected'); }} className="flex-1 bg-red-50 hover:bg-red-500 hover:text-white text-red-500 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5" title="Reject">
                            <XCircle size={15} /> Reject
                          </button>
                        </>
                      )}
                      
                      {/* Mark as Paid - only for UNDER_REVIEW status (approved but unpaid) */}
                      {v.status === 'under_review' && v.payment_status !== 'paid' && (
                        <button onClick={() => { setPayModal(v); setPayRef(''); }} className="flex-1 bg-emerald-50 hover:bg-emerald-100 text-emerald-600 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5" title="Mark as Paid">
                          <DollarSign size={15} /> Mark Paid
                        </button>
                      )}
                      
                      {/* No action buttons for APPEALED status - waiting for appeal decision */}
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Pagination */}
          <Pagination 
            pagination={pagination} 
            onPageChange={goToPage}
            onPageSizeChange={changePageSize}
          />
        </div>
      </div>

      {resolvedFines.length > 0 && (
        <div className="bg-white rounded-2xl border border-slate-100 shadow-sm relative">
          <div className="p-6 border-b border-slate-100">
            <h3 className="font-black text-slate-800 flex items-center gap-2">
              <DollarSign size={16} className="text-emerald-500" /> 
              Payment History
              <button onClick={() => toggleTooltip('payment-history')} className="ml-auto text-slate-400 hover:text-emerald-600 transition-colors" title="What is this?">
                <HelpCircle size={16} />
              </button>
            </h3>
            {activeTooltip === 'payment-history' && (
              <div className="absolute top-16 right-6 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50">
                <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                  <X size={14} />
                </button>
                {tooltipContent['payment-history']}
              </div>
            )}
          </div>
          {/* Desktop Table View - Hidden on mobile */}
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full min-w-[900px]">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-100">
                  {['Ticket', 'Facility', 'Amount', 'Status', 'Payment Status', 'Paid Date', 'Reference'].map(h => (
                    <th key={h} className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest whitespace-nowrap">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {resolvedFines.slice(0, 10).map((v, i) => (
                  <tr key={i} className="hover:bg-slate-50/50 transition-colors">
                    <td className="px-5 py-4 font-mono font-bold text-slate-700 text-sm">{v.ticket_number || `T-${v.id?.slice(0, 6)}`}</td>
                    <td className="px-5 py-4 text-sm text-slate-600">{v.facility_name}</td>
                    <td className="px-5 py-4 font-bold text-slate-700 text-sm">{formatCurrency(v.penalty_amount)}</td>
                    <td className="px-5 py-4"><span className="px-2.5 py-1 rounded-lg text-[10px] font-bold bg-emerald-50 text-emerald-600">{capitalize(v.status)}</span></td>
                    <td className="px-5 py-4">
                      <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold ${v.payment_status === 'paid' ? 'bg-emerald-100 text-emerald-600' : 'bg-amber-100 text-amber-600'}`}>
                        {capitalize(v.payment_status || 'pending')}
                      </span>
                    </td>
                    <td className="px-5 py-4 text-xs text-slate-500">{v.payment_date ? new Date(v.payment_date).toLocaleDateString() : 'N/A'}</td>
                    <td className="px-5 py-4 text-xs font-mono text-slate-500">{v.payment_reference || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile Card View - Hidden on desktop */}
          <div className="md:hidden divide-y divide-slate-100">
            {resolvedFines.slice(0, 10).map((v, i) => (
              <div key={i} className="p-4 space-y-3">
                {/* Header with Ticket & Status */}
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <p className="font-mono font-bold text-slate-700 text-sm truncate">
                      {v.ticket_number || `T-${v.id?.slice(0, 6)}`}
                    </p>
                    <p className="text-sm text-slate-600 mt-1">{v.facility_name}</p>
                  </div>
                  <span className="px-2.5 py-1 rounded-lg text-[10px] font-bold bg-emerald-50 text-emerald-600 flex-shrink-0">
                    {capitalize(v.status)}
                  </span>
                </div>

                {/* Details Grid */}
                <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100">
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Amount</p>
                    <p className="text-sm font-bold text-slate-700 mt-0.5">{formatCurrency(v.penalty_amount)}</p>
                  </div>
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Payment Status</p>
                    <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold inline-block mt-0.5 ${v.payment_status === 'paid' ? 'bg-emerald-100 text-emerald-600' : 'bg-amber-100 text-amber-600'}`}>
                      {capitalize(v.payment_status || 'pending')}
                    </span>
                  </div>
                </div>

                {/* Paid Date & Reference */}
                <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100">
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Paid Date</p>
                    <p className="text-xs text-slate-500 mt-0.5">{v.payment_date ? new Date(v.payment_date).toLocaleDateString() : 'N/A'}</p>
                  </div>
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Reference</p>
                    <p className="text-xs font-mono text-slate-500 mt-0.5">{v.payment_reference || '—'}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {selectedViolation && (
        <Modal isOpen={!!selectedViolation} onClose={() => setSelectedViolation(null)} title={`Fine Details - ${selectedViolation.ticket_number || selectedViolation.id?.slice(0, 8)}`}>
          <div className="p-6 space-y-5">
            <div className="grid grid-cols-2 gap-4">
              <div><p className="text-xs text-slate-400 font-bold">Facility</p><p className="font-bold text-slate-800">{selectedViolation.facility_name}</p></div>
              <div><p className="text-xs text-slate-400 font-bold">Violation Type</p><p className="text-sm text-slate-700">{capitalize(selectedViolation.violation_type)}</p></div>
              <div><p className="text-xs text-slate-400 font-bold">Severity</p><Badge text={selectedViolation.severity_level || 'High'} className={getSeverityStyle(selectedViolation.severity_level || 'High')} /></div>
              <div><p className="text-xs text-slate-400 font-bold">Status</p><span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold ${getStatusStyle(selectedViolation.status)}`}>{capitalize(selectedViolation.status)}</span></div>
            </div>

            <div className="bg-slate-50 rounded-xl p-4 space-y-3">
              <h4 className="font-bold text-slate-800 text-sm">Penalty Breakdown</h4>
              <div className="grid grid-cols-2 gap-2 text-sm">
                <p className="text-slate-500">Base Penalty:</p><p className="font-bold">{formatCurrency(selectedViolation.base_penalty || selectedViolation.penalty_amount)}</p>
                <p className="text-slate-500">Severity Multiplier:</p><p className="font-bold">×{selectedViolation.severity_multiplier || 1.0}</p>
                <p className="text-slate-500">Duration Multiplier:</p><p className="font-bold">×{selectedViolation.duration_multiplier || 1.0}</p>
                <p className="text-slate-500">Repeat Offense:</p><p className="font-bold">×{selectedViolation.repeat_offense_multiplier || 1.0}</p>
              </div>
              <div className="border-t border-slate-200 pt-2 flex justify-between">
                <p className="font-black text-slate-800">Total Penalty</p>
                <p className="font-black text-red-600">{formatCurrency(selectedViolation.penalty_amount)}</p>
              </div>
            </div>

            <div className="bg-slate-50 rounded-xl p-4">
              <h4 className="font-bold text-slate-800 text-sm mb-2 flex items-center gap-2"><DollarSign size={14} /> Payment Info</h4>
              <div className="grid grid-cols-2 gap-2 text-sm">
                <p className="text-slate-500">Payment Status:</p>
                <p><span className={`px-2 py-0.5 rounded text-[10px] font-bold ${selectedViolation.payment_status === 'paid' ? 'bg-emerald-100 text-emerald-600' : 'bg-amber-100 text-amber-600'}`}>{capitalize(selectedViolation.payment_status || 'pending')}</span></p>
                <p className="text-slate-500">Due Date:</p><p className="font-bold text-slate-700">{selectedViolation.payment_due_date ? new Date(selectedViolation.payment_due_date).toLocaleDateString() : 'N/A'}</p>
                {selectedViolation.payment_date && (
                  <><p className="text-slate-500">Paid Date:</p><p className="font-bold text-emerald-700">{new Date(selectedViolation.payment_date).toLocaleDateString()}</p></>
                )}
                {selectedViolation.payment_reference && (
                  <><p className="text-slate-500">Reference:</p><p className="font-mono text-sm">{selectedViolation.payment_reference}</p></>
                )}
              </div>
            </div>

            {/* Email Notification Status */}
            {selectedViolation.email_sent_at && (
              <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-4">
                <h4 className="font-bold text-emerald-800 text-sm mb-2 flex items-center gap-2">
                  <Mail size={14} /> Email Notification
                </h4>
                <div className="grid grid-cols-1 gap-1 text-sm">
                  <p className="text-emerald-700">
                    ✅ Sent on {new Date(selectedViolation.email_sent_at).toLocaleString()}
                  </p>
                </div>
              </div>
            )}
            {selectedViolation.email_error && !selectedViolation.email_sent_at && (
              <div className="bg-red-50 border border-red-200 rounded-xl p-4">
                <h4 className="font-bold text-red-800 text-sm mb-2 flex items-center gap-2">
                  <Mail size={14} /> Email Notification
                </h4>
                <div className="grid grid-cols-1 gap-1 text-sm">
                  <p className="text-red-700">
                    ❌ Failed — {selectedViolation.email_error}
                  </p>
                </div>
              </div>
            )}

            {selectedViolation.repeat_offense_multiplier && selectedViolation.repeat_offense_multiplier > 1.0 && (
              <div className="bg-orange-50 border border-orange-200 p-3 rounded-xl flex items-center gap-2">
                <AlertTriangle size={16} className="text-orange-500 flex-shrink-0" />
                <p className="text-sm text-orange-700 font-semibold">
                  Repeat Offense — ×{selectedViolation.repeat_offense_multiplier} multiplier applied
                </p>
              </div>
            )}
          </div>
        </Modal>
      )}

      {payModal && (
        <Modal isOpen={!!payModal} onClose={() => { setPayModal(null); setPayRef(''); }} title="Record Payment">
          <div className="p-6 space-y-4">
            <p className="text-sm text-slate-600">
              Recording payment for ticket <span className="font-bold text-slate-800">{payModal.ticket_number || payModal.id?.slice(0, 8)}</span>
              — Amount: <span className="font-bold text-red-600">{formatCurrency(payModal.penalty_amount)}</span>
            </p>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Payment Reference (receipt/challan #)</label>
              <input
                type="text"
                value={payRef}
                onChange={e => setPayRef(e.target.value)}
                placeholder="e.g. CH-2026-0425-001"
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm"
              />
            </div>
            <div className="flex gap-3 pt-4">
              <button onClick={() => { setPayModal(null); setPayRef(''); }} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold">Cancel</button>
              <button onClick={handleMarkPaid} disabled={!payRef} className="flex-1 px-4 py-2 bg-emerald-600 text-white rounded-xl font-bold hover:bg-emerald-700 disabled:opacity-50">
                Confirm Payment
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Fine Configuration Section - Super Admin Only */}
      {hasPermission('canManageFines') && fineConfig && (
        <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-6">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-lg font-black text-slate-800 flex items-center gap-2">
                <Settings size={20} className="text-indigo-600" />
                Fine Configuration
              </h2>
              <p className="text-slate-400 text-sm mt-0.5">Manage base penalty amounts for violation types</p>
            </div>
            <button 
              onClick={fetchFineConfig} 
              disabled={configLoading}
              className="flex items-center gap-2 text-sm text-slate-500 border border-slate-200 rounded-xl px-4 py-2 hover:bg-slate-50 transition-colors disabled:opacity-50"
            >
              <RefreshCw size={15} className={configLoading ? 'animate-spin' : ''} /> 
              {configLoading ? 'Loading...' : 'Refresh'}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {Object.entries(fineConfig.base_penalties || {}).map(([violationType, amount]) => {
              const isEditing = editingFine === violationType;
              const displayName = violationType.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
              
              return (
                <div key={violationType} className="border border-slate-200 rounded-xl p-4 hover:border-indigo-300 transition-colors">
                  <div className="flex items-start justify-between mb-3">
                    <div>
                      <h3 className="font-bold text-slate-700 text-sm capitalize">{displayName}</h3>
                      <p className="text-xs text-slate-400 mt-0.5">Base Penalty</p>
                    </div>
                    {!isEditing && (
                      <button
                        onClick={() => {
                          setEditingFine(violationType);
                          setEditAmount(amount.toString());
                        }}
                        className="text-xs text-indigo-600 hover:text-indigo-700 font-semibold"
                      >
                        Edit
                      </button>
                    )}
                  </div>
                  
                  {isEditing ? (
                    <div className="space-y-2">
                      <input
                        type="number"
                        value={editAmount}
                        onChange={(e) => setEditAmount(e.target.value)}
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                        placeholder="Enter amount"
                        min="0"
                        autoFocus
                      />
                      <div className="flex gap-2">
                        <button
                          onClick={() => handleUpdateFine(violationType)}
                          className="flex-1 px-3 py-1.5 bg-indigo-600 text-white text-xs font-bold rounded-lg hover:bg-indigo-700 transition-colors"
                        >
                          Save
                        </button>
                        <button
                          onClick={() => {
                            setEditingFine(null);
                            setEditAmount('');
                          }}
                          className="flex-1 px-3 py-1.5 border border-slate-300 text-slate-700 text-xs font-bold rounded-lg hover:bg-slate-50 transition-colors"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-baseline gap-1">
                      <span className="text-2xl font-black text-slate-800">₨{amount.toLocaleString()}</span>
                      <span className="text-xs text-slate-400">PKR</span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-xl">
            <p className="text-sm text-blue-800">
              <strong>Note:</strong> Changes to fine amounts will apply to new violations only. Existing violations will retain their original fine amounts.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
