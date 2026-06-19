import { useState, useCallback } from 'react';
import { ShieldAlert, CheckCircle, XCircle, Eye, FileText, Clock, RefreshCw, Upload, Download, Calendar, User, MessageSquare, HelpCircle, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useAppeals } from '../hooks/useViolations';
import { approveAppeal, rejectAppeal, getAppealTimeline } from '../api/violations';
import { Modal } from '../components/ui/Modal';
import { Badge } from '../components/ui/Badge';
import { Pagination } from '../components/ui/Pagination';
import { getSeverityStyle, getStatusStyle } from '../utils/styles';
import { capitalize, formatDateTime } from '../utils/formatters';
import { usePermissions } from '../hooks/usePermissions';

const APPEAL_STATUS_MAP = {
  submitted: 'bg-blue-50 text-blue-600',
  under_review: 'bg-amber-50 text-amber-600',
  additional_info_requested: 'bg-yellow-50 text-yellow-600',
  hearing_scheduled: 'bg-purple-50 text-purple-600',
  in_deliberation: 'bg-orange-50 text-orange-600',
  decision_made: 'bg-sky-50 text-sky-600',
  closed: 'bg-slate-50 text-slate-600',
  withdrawn: 'bg-red-50 text-red-600',
};

const getAppealStatusStyle = (status) => {
  if (!status) return 'bg-slate-50 text-slate-600';
  return APPEAL_STATUS_MAP[status.toLowerCase()] || 'bg-slate-50 text-slate-600';
};

export default function AppealManagementPage({ showToast, isDarkMode }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const { appeals, setAppeals, loading, refetch, pagination, goToPage, changePageSize } = useAppeals(authToken);

  const [selectedAppeal, setSelectedAppeal] = useState(null);
  const [decisionModal, setDecisionModal] = useState(null);
  const [decisionReason, setDecisionReason] = useState('');
  const [reviewNotes, setReviewNotes] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [appealTimeline, setAppealTimeline] = useState([]);
  const [showTimeline, setShowTimeline] = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [timelineLoading, setTimelineLoading] = useState(false);
  const [activeTooltip, setActiveTooltip] = useState(null);

  if (!hasPermission('canManageFines')) {
    return (
      <div className={`p-8 ${isDarkMode ? 'bg-slate-900' : ''}`}>
        <div className="max-w-2xl mx-auto text-center">
          <div className={`border p-8 rounded-2xl ${isDarkMode ? 'bg-red-900/20 border-red-800' : 'bg-red-50 border-red-200'}`}>
            <ShieldAlert size={48} className={isDarkMode ? 'text-red-400 mx-auto mb-4' : 'text-red-500 mx-auto mb-4'} />
            <h2 className={`text-xl font-black mb-2 ${isDarkMode ? 'text-red-300' : 'text-red-900'}`}>Access Denied</h2>
            <p className={isDarkMode ? 'text-red-300' : 'text-red-700'}>Only EPA Authority and Super Admin can manage appeals.</p>
          </div>
        </div>
      </div>
    );
  }

  const filteredAppeals = statusFilter
    ? appeals.filter(a => a.status === statusFilter)
    : appeals;

  const handleApprove = async () => {
    if (!decisionModal) return;
    try {
      await approveAppeal(authToken, decisionModal.id, decisionReason, reviewNotes);
      // Update local state with correct field name and decision
      setAppeals(prev => prev.map(a => a.id === decisionModal.id ? { 
        ...a, 
        status: 'decision_made', 
        decision: 'appeal_granted',
        reviewer_id: user?.id 
      } : a));
      showToast?.('Appeal approved successfully');
      setDecisionModal(null);
      setDecisionReason('');
      setReviewNotes('');
    } catch (err) { showToast?.(err.message, 'error'); }
  };

  const handleReject = async () => {
    if (!decisionModal) return;
    try {
      await rejectAppeal(authToken, decisionModal.id, decisionReason, reviewNotes);
      // Update local state with correct field name and decision
      setAppeals(prev => prev.map(a => a.id === decisionModal.id ? { 
        ...a, 
        status: 'decision_made', 
        decision: 'appeal_denied',
        reviewer_id: user?.id 
      } : a));
      showToast?.('Appeal rejected');
      setDecisionModal(null);
      setDecisionReason('');
      setReviewNotes('');
    } catch (err) { showToast?.(err.message, 'error'); }
  };

  const handleViewTimeline = async (appeal) => {
    setSelectedAppeal(appeal);
    setShowTimeline(true);
    setTimelineLoading(true);
    try {
      // Fetch appeal-specific timeline instead of violation timeline
      const timelineData = await getAppealTimeline(authToken, appeal.id);
      
      // Backend returns timeline array directly
      const events = timelineData.timeline || [];
      
      setAppealTimeline(events);
    } catch (err) {
      showToast?.('Failed to load timeline', 'error');
      console.error('Timeline error:', err);
      setAppealTimeline([]);
    } finally {
      setTimelineLoading(false);
    }
  };

  const handleFileUpload = (event) => {
    const files = Array.from(event.target.files);
    setUploadedFiles(prev => [...prev, ...files]);
  };

  const handleFileDownload = (fileUrl, fileName) => {
    const link = document.createElement('a');
    link.href = fileUrl;
    link.download = fileName;
    link.click();
  };

  // Help tooltip content for each section
  const tooltipContent = {
    'appeal-management': 'Review appeals submitted by facility owners against violations. Approve to resolve violation, reject to keep it active.',
    'submitted': 'New appeals awaiting initial review by EPA Authority or Enforcement Officer.',
    'under-review': 'Appeals being actively reviewed. Decision pending.',
    'decision-made': 'Final decision reached. Approved appeals resolve the violation; rejected appeals keep it active.',
    'actions': {
      'view': 'See full appeal details, evidence, and timeline of events',
      'approve': 'Accept the appeal - violation status changes to "resolved" and fine is cancelled',
      'reject': 'Deny the appeal - violation remains active and payment is still required'
    }
  };

  const toggleTooltip = (key) => {
    setActiveTooltip(activeTooltip === key ? null : key);
  };

  return (
    <div className={`space-y-4 sm:space-y-6 ${isDarkMode ? 'bg-slate-900' : ''}`}>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="relative">
          <h1 className={`text-xl sm:text-2xl font-black ${isDarkMode ? 'text-white' : 'text-slate-800'} flex items-center gap-2`}>
            Appeal Management
            <button onClick={() => toggleTooltip('appeal-management')} className="text-slate-400 hover:text-emerald-600 transition-colors" title="What is this?">
              <HelpCircle size={18} />
            </button>
          </h1>
          {activeTooltip === 'appeal-management' && (
            <div className="absolute top-10 left-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-80">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['appeal-management']}
            </div>
          )}
          <p className={`text-xs sm:text-sm mt-0.5 ${isDarkMode ? 'text-slate-400' : 'text-slate-400'}`}>Review and decide on violation appeals</p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={statusFilter}
            onChange={e => setStatusFilter(e.target.value)}
            className={`px-3 py-2 border rounded-xl text-sm font-bold ${isDarkMode ? 'bg-slate-800 border-slate-700 text-slate-300' : 'bg-white border-slate-200 text-slate-600'}`}
          >
            <option value="">All Appeals</option>
            <option value="submitted">Submitted</option>
            <option value="under_review">Under Review</option>
            <option value="decision_made">Decision Made</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
          </select>
          <button onClick={refetch} className={`flex items-center gap-2 text-sm border rounded-xl px-4 py-2 transition-colors ${isDarkMode ? 'text-slate-300 border-slate-700 hover:bg-slate-800' : 'text-slate-500 border-slate-200 hover:bg-slate-50'}`}>
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
        </div>
      </div>

      <div className={`rounded-2xl border shadow-sm overflow-hidden ${isDarkMode ? 'bg-slate-800 border-slate-700' : 'bg-white border-slate-100'}`}>
        {/* Desktop Table View - Hidden on mobile */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full min-w-[900px]">
            <thead>
              <tr className={`border-b ${isDarkMode ? 'bg-slate-900 border-slate-700' : 'bg-slate-50 border-slate-100'}`}>
                {['Appeal #', 'Ticket #', 'Violation', 'Appellant', 'Reason', 'Status', 'Submitted', 'Actions'].map(h => (
                  <th key={h} className={`px-5 py-4 text-[10px] font-black uppercase tracking-widest whitespace-nowrap text-left ${isDarkMode ? 'text-slate-400' : 'text-slate-400'}`}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className={`divide-y ${isDarkMode ? 'divide-slate-700' : 'divide-slate-50'}`}>
              {loading ? (
                <tr><td colSpan={8} className={`px-5 py-12 text-center ${isDarkMode ? 'text-slate-400' : 'text-slate-400'}`}>
                  <RefreshCw size={24} className="animate-spin mx-auto mb-2" />
                  <p className="font-bold">Loading appeals...</p>
                </td></tr>
              ) : filteredAppeals.length === 0 ? (
                <tr><td colSpan={8} className={`px-5 py-12 text-center ${isDarkMode ? 'text-slate-400' : 'text-slate-400'}`}>
                  <FileText size={32} className={`mx-auto mb-3 ${isDarkMode ? 'text-slate-600' : 'text-slate-300'}`} />
                  <p className="font-bold">No appeals found</p>
                  <p className={`text-xs mt-1 ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>All appeals will appear here once facility owners submit them.</p>
                </td></tr>
              ) : (
                filteredAppeals.map((a, i) => {
                  const violation = a.violation_details || {};
                  return (
                    <tr key={i} className={`transition-colors ${isDarkMode ? 'hover:bg-slate-800/50' : 'hover:bg-slate-50/50'}`}>
                      <td className={`px-5 py-4 font-mono font-bold text-sm ${isDarkMode ? 'text-slate-300' : 'text-slate-700'}`}>{a.appeal_number || a.id?.slice(0, 8)}</td>
                      <td className={`px-5 py-4 font-mono text-sm ${isDarkMode ? 'text-slate-400' : 'text-slate-600'}`}>{a.ticket_number || a.violation_ticket_id?.slice(0, 8)}</td>
                      <td className="px-5 py-4">
                        <p className={`font-bold text-sm ${isDarkMode ? 'text-slate-300' : 'text-slate-700'}`}>{violation?.violation_type?.replace(/_/g, ' ') || 'N/A'}</p>
                        <p className={`text-[10px] ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                          Severity: <Badge text={violation?.severity_level || 'N/A'} className={getSeverityStyle(violation?.severity_level)} />
                        </p>
                      </td>
                      <td className={`px-5 py-4 text-sm ${isDarkMode ? 'text-slate-400' : 'text-slate-600'}`}>{a.appellant_name || a.appellant_id?.slice(0, 8) || 'Unknown'}</td>
                      <td className={`px-5 py-4 text-sm max-w-[150px] truncate ${isDarkMode ? 'text-slate-400' : 'text-slate-600'}`}>{a.appeal_reason?.replace(/_/g, ' ') || 'N/A'}</td>
                      <td className="px-5 py-4">
                        <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold ${getAppealStatusStyle(a.status)}`}>
                          {capitalize(a.status || 'submitted')}
                        </span>
                      </td>
                      <td className={`px-5 py-4 text-xs whitespace-nowrap ${isDarkMode ? 'text-slate-500' : 'text-slate-500'}`}>
                        <div className="flex items-center gap-1">
                          <Clock size={11} /> {a.created_at ? new Date(a.created_at).toLocaleDateString() : 'N/A'}
                        </div>
                      </td>
                      <td className="px-5 py-4">
                        <div className="flex gap-2">
                          <button
                            onClick={() => setSelectedAppeal(a)}
                            className={`p-2 rounded-lg transition-colors ${isDarkMode ? 'bg-slate-700 hover:bg-slate-600 text-slate-300' : 'bg-slate-100 hover:bg-slate-200 text-slate-600'}`}
                            title="View Details"
                          >
                            <Eye size={15} />
                          </button>
                          <button
                            onClick={() => handleViewTimeline(a)}
                            className={`p-2 rounded-lg transition-colors ${isDarkMode ? 'bg-blue-900/20 hover:bg-blue-800/20 text-blue-400' : 'bg-blue-100 hover:bg-blue-200 text-blue-600'}`}
                            title="View Timeline"
                          >
                            <Clock size={15} />
                          </button>
                          {(a.status === 'submitted' || a.status === 'under_review' || a.status === 'additional_info_requested' || a.status === 'hearing_scheduled' || a.status === 'in_deliberation') && (
                            <>
                              <button
                                onClick={() => { setDecisionModal(a); setDecisionReason(''); setReviewNotes(''); }}
                                className={`p-2 rounded-lg transition-colors ${isDarkMode ? 'bg-emerald-900/20 hover:bg-emerald-800/20 text-emerald-400' : 'bg-emerald-50 hover:bg-emerald-100 text-emerald-600'}`}
                                title="Approve"
                              >
                                <CheckCircle size={15} />
                              </button>
                              <button
                                onClick={() => { setDecisionModal(a); setDecisionReason(''); setReviewNotes(''); }}
                                className={`p-2 rounded-lg transition-colors ${isDarkMode ? 'bg-red-900/20 hover:bg-red-800/20 text-red-400' : 'bg-red-50 hover:bg-red-100 text-red-500'}`}
                                title="Reject"
                              >
                                <XCircle size={15} />
                              </button>
                            </>
                          )}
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
        <div className={`md:hidden divide-y ${isDarkMode ? 'divide-slate-700' : 'divide-slate-100'}`}>
          {loading ? (
            <div className={`px-5 py-12 text-center ${isDarkMode ? 'text-slate-400' : 'text-slate-400'}`}>
              <RefreshCw size={24} className="animate-spin mx-auto mb-2" />
              <p className="font-bold">Loading appeals...</p>
            </div>
          ) : filteredAppeals.length === 0 ? (
            <div className={`px-5 py-12 text-center ${isDarkMode ? 'text-slate-400' : 'text-slate-400'}`}>
              <FileText size={32} className={`mx-auto mb-3 ${isDarkMode ? 'text-slate-600' : 'text-slate-300'}`} />
              <p className="font-bold">No appeals found</p>
              <p className={`text-xs mt-1 ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>All appeals will appear here once facility owners submit them.</p>
            </div>
          ) : (
            filteredAppeals.map((a, i) => {
              const violation = a.violation_details || {};
              return (
                <div key={i} className="p-4 space-y-3">
                  {/* Header with Appeal # & Status */}
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1 min-w-0">
                      <p className={`font-mono font-bold text-sm truncate ${isDarkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                        {a.appeal_number || a.id?.slice(0, 8)}
                      </p>
                      <p className={`text-[10px] ${isDarkMode ? 'text-slate-500' : 'text-slate-400'} mt-0.5`}>Ticket: {a.ticket_number || a.violation_ticket_id?.slice(0, 8)}</p>
                      <p className={`font-bold text-sm mt-1 ${isDarkMode ? 'text-slate-300' : 'text-slate-700'}`}>{violation?.violation_type?.replace(/_/g, ' ') || 'N/A'}</p>
                    </div>
                    <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold flex-shrink-0 ${getAppealStatusStyle(a.status)}`}>
                      {capitalize(a.status || 'submitted')}
                    </span>
                  </div>

                  {/* Details Grid */}
                  <div className={`grid grid-cols-2 gap-3 pt-2 border-t ${isDarkMode ? 'border-slate-700' : 'border-slate-100'}`}>
                    <div>
                      <p className={`text-[10px] font-bold uppercase tracking-wider ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>Appellant</p>
                      <p className={`text-sm ${isDarkMode ? 'text-slate-400' : 'text-slate-600'} mt-0.5`}>{a.appellant_name || a.appellant_id?.slice(0, 8) || 'Unknown'}</p>
                    </div>
                    <div>
                      <p className={`text-[10px] font-bold uppercase tracking-wider ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>Reason</p>
                      <p className={`text-sm max-w-[150px] truncate ${isDarkMode ? 'text-slate-400' : 'text-slate-600'} mt-0.5`}>{a.appeal_reason?.replace(/_/g, ' ') || 'N/A'}</p>
                    </div>
                  </div>

                  {/* Submitted Date */}
                  <div className={`pt-2 border-t ${isDarkMode ? 'border-slate-700' : 'border-slate-100'}`}>
                    <p className={`text-[10px] font-bold uppercase tracking-wider ${isDarkMode ? 'text-slate-500' : 'text-slate-400'} mb-1`}>Submitted</p>
                    <div className={`flex items-center gap-1 text-xs ${isDarkMode ? 'text-slate-500' : 'text-slate-500'}`}>
                      <Clock size={11} /> {a.created_at ? new Date(a.created_at).toLocaleDateString() : 'N/A'}
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex gap-2 pt-2">
                    <button
                      onClick={() => setSelectedAppeal(a)}
                      className={`flex-1 p-2 rounded-lg transition-colors flex items-center justify-center gap-1.5 ${isDarkMode ? 'bg-slate-700 hover:bg-slate-600 text-slate-300' : 'bg-slate-100 hover:bg-slate-200 text-slate-600'}`}
                      title="View Details"
                    >
                      <Eye size={15} /> View
                    </button>
                    <button
                      onClick={() => handleViewTimeline(a)}
                      className={`flex-1 p-2 rounded-lg transition-colors flex items-center justify-center gap-1.5 ${isDarkMode ? 'bg-blue-900/20 hover:bg-blue-800/20 text-blue-400' : 'bg-blue-100 hover:bg-blue-200 text-blue-600'}`}
                      title="View Timeline"
                    >
                      <Clock size={15} /> Timeline
                    </button>
                    {(a.status === 'submitted' || a.status === 'under_review' || a.status === 'additional_info_requested' || a.status === 'hearing_scheduled' || a.status === 'in_deliberation') && (
                      <>
                        <button
                          onClick={() => { setDecisionModal(a); setDecisionReason(''); setReviewNotes(''); }}
                          className={`flex-1 p-2 rounded-lg transition-colors flex items-center justify-center gap-1.5 ${isDarkMode ? 'bg-emerald-900/20 hover:bg-emerald-800/20 text-emerald-400' : 'bg-emerald-50 hover:bg-emerald-100 text-emerald-600'}`}
                          title="Approve"
                        >
                          <CheckCircle size={15} /> Approve
                        </button>
                        <button
                          onClick={() => { setDecisionModal(a); setDecisionReason(''); setReviewNotes(''); }}
                          className={`flex-1 p-2 rounded-lg transition-colors flex items-center justify-center gap-1.5 ${isDarkMode ? 'bg-red-900/20 hover:bg-red-800/20 text-red-400' : 'bg-red-50 hover:bg-red-100 text-red-500'}`}
                          title="Reject"
                        >
                          <XCircle size={15} /> Reject
                        </button>
                      </>
                    )}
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

      {selectedAppeal && (
        <Modal isOpen={!!selectedAppeal} onClose={() => setSelectedAppeal(null)} title={`Appeal ${selectedAppeal.appeal_number || selectedAppeal.id?.slice(0, 8)}`}>
          <div className="p-6 space-y-5">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className={`text-xs font-bold uppercase tracking-wider mb-1 ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>Status</p>
                <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold ${getAppealStatusStyle(selectedAppeal.status)}`}>
                  {capitalize(selectedAppeal.status || 'submitted')}
                </span>
              </div>
              <div>
                <p className={`text-xs font-bold uppercase tracking-wider mb-1 ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>Ticket #</p>
                <p className={`text-sm font-bold ${isDarkMode ? 'text-slate-300' : 'text-slate-700'}`}>{selectedAppeal.ticket_number || 'N/A'}</p>
              </div>
            </div>

            <div className={`rounded-xl p-4 space-y-2 ${isDarkMode ? 'bg-slate-900' : 'bg-slate-50'}`}>
              <h4 className={`font-bold text-sm flex items-center gap-2 ${isDarkMode ? 'text-slate-100' : 'text-slate-800'}`}><ShieldAlert size={14} /> Violation Details</h4>
              {selectedAppeal.violation_details ? (
                <div className="grid grid-cols-2 gap-2 text-sm">
                  <p className={isDarkMode ? 'text-slate-500' : 'text-slate-500'}>Type:</p><p className={`font-bold ${isDarkMode ? 'text-slate-300' : 'text-slate-700'}`}>{selectedAppeal.violation_details.violation_type?.replace(/_/g, ' ') || 'N/A'}</p>
                  <p className={isDarkMode ? 'text-slate-500' : 'text-slate-500'}>Severity:</p><Badge text={selectedAppeal.violation_details.severity_level || 'N/A'} className={getSeverityStyle(selectedAppeal.violation_details.severity_level)} />
                  <p className={isDarkMode ? 'text-slate-500' : 'text-slate-500'}>Penalty:</p><p className={`font-bold ${isDarkMode ? 'text-red-400' : 'text-red-600'}`}>PKR {selectedAppeal.violation_details.penalty_amount?.toLocaleString() || 0}</p>
                  <p className={isDarkMode ? 'text-slate-500' : 'text-slate-500'}>Status:</p><span className={`px-2 py-0.5 rounded text-[10px] font-bold ${getStatusStyle(selectedAppeal.violation_details.status)}`}>{capitalize(selectedAppeal.violation_details.status)}</span>
                </div>
              ) : (
                <p className="text-sm text-slate-400">Violation details not available</p>
              )}
            </div>

            <div>
              <p className={`text-xs font-bold uppercase tracking-wider mb-1 ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>Appeal Reason</p>
              <p className={`text-sm font-medium ${isDarkMode ? 'text-slate-300' : 'text-slate-700'}`}>{selectedAppeal.appeal_reason?.replace(/_/g, ' ') || 'N/A'}</p>
            </div>
            {selectedAppeal.appeal_description && (
              <div>
                <p className={`text-xs font-bold uppercase tracking-wider mb-1 ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>Description</p>
                <p className={`text-sm rounded-xl p-3 ${isDarkMode ? 'text-slate-400 bg-slate-800' : 'text-slate-600 bg-slate-50'}`}>{selectedAppeal.appeal_description}</p>
              </div>
            )}
            {selectedAppeal.decision_reason && (
              <div>
                <p className={`text-xs font-bold uppercase tracking-wider mb-1 ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>Decision Reason</p>
                <p className={`text-sm ${isDarkMode ? 'text-slate-400' : 'text-slate-600'}`}>{selectedAppeal.decision_reason}</p>
              </div>
            )}
            <p className={`text-[10px] ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>Submitted: {formatDateTime(selectedAppeal.created_at)}</p>
          </div>
        </Modal>
      )}

      {decisionModal && (
        <Modal isOpen={!!decisionModal} onClose={() => { setDecisionModal(null); setDecisionReason(''); setReviewNotes(''); }} title="Review Appeal Decision">
          <div className="p-6 space-y-4">
            <p className="text-sm text-slate-600">
              Reviewing appeal for ticket <span className="font-bold text-slate-800">{decisionModal.ticket_number || decisionModal.violation_ticket_id?.slice(0, 8)}</span>
              {decisionModal.violation_details?.penalty_amount && (
                <span>Penalty: <span className="font-bold text-red-600">PKR {decisionModal.violation_details.penalty_amount.toLocaleString()}</span></span>
              )}
            </p>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Decision Reason</label>
              <textarea
                value={decisionReason}
                onChange={e => setDecisionReason(e.target.value)}
                rows={3}
                placeholder="Explain your decision..."
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Review Notes (internal)</label>
              <textarea
                value={reviewNotes}
                onChange={e => setReviewNotes(e.target.value)}
                rows={2}
                placeholder="Internal notes..."
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="flex gap-3 pt-4">
              <button onClick={() => { setDecisionModal(null); setDecisionReason(''); setReviewNotes(''); }} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold hover:bg-slate-50">
                Cancel
              </button>
              <button onClick={handleReject} className="flex-1 px-4 py-2 bg-red-500 text-white rounded-xl font-bold hover:bg-red-600 transition-colors">
                Reject
              </button>
              <button onClick={handleApprove} className="flex-1 px-4 py-2 bg-emerald-600 text-white rounded-xl font-bold hover:bg-emerald-700 transition-colors">
                Approve
              </button>
            </div>
          </div>
        </Modal>
      )}

      {showTimeline && (
        <Modal isOpen={showTimeline} onClose={() => { setShowTimeline(false); setSelectedAppeal(null); setAppealTimeline([]); }} title={`Appeal Timeline - ${selectedAppeal?.appeal_number || selectedAppeal?.id?.slice(0, 8)}`}>
          <div className="p-6 space-y-4">
            {timelineLoading ? (
              <div className="text-center py-8">
                <RefreshCw size={24} className="animate-spin mx-auto mb-2 text-blue-600" />
                <p className="text-slate-500">Loading timeline...</p>
              </div>
            ) : appealTimeline.length === 0 ? (
              <div className="text-center py-8">
                <Clock size={32} className="text-slate-300 mx-auto mb-3" />
                <p className="text-slate-400 font-bold">No timeline events found</p>
                <p className="text-slate-300 text-sm">Timeline events will appear here as the appeal progresses.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {appealTimeline.map((event, index) => (
                  <div key={index} className="flex gap-3 p-3 bg-slate-50 rounded-xl">
                    <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center flex-shrink-0">
                      <User size={14} className="text-blue-600" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-sm font-bold text-slate-800">{event.event_type?.replace(/_/g, ' ') || 'Event'}</span>
                        <span className="text-xs text-slate-400"> {formatDateTime(event.timestamp)}</span>
                      </div>
                      <p className="text-sm text-slate-600">{event.description || 'No description available'}</p>
                      {event.performed_by && (
                        <p className="text-xs text-slate-400 mt-1">By: {event.performed_by}</p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Modal>
      )}
    </div>
  );
}