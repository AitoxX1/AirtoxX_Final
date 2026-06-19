import { useState } from 'react';
import { FileText, Clock, ShieldAlert, Eye, CheckCircle, XCircle, AlertTriangle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useAppeals } from '../hooks/useViolations';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { Pagination } from '../components/ui/Pagination';
import { getSeverityStyle, getStatusStyle } from '../utils/styles';
import { capitalize, formatDateTime, formatCurrency } from '../utils/formatters';

const APPEAL_STATUS_MAP = {
  submitted: 'bg-blue-50 text-blue-600',
  under_review: 'bg-amber-50 text-amber-600',
  approved: 'bg-emerald-50 text-emerald-600',
  rejected: 'bg-red-50 text-red-600',
  decision_made: 'bg-purple-50 text-purple-600',
  additional_info_requested: 'bg-orange-50 text-orange-600',
  hearing_scheduled: 'bg-indigo-50 text-indigo-600',
  in_deliberation: 'bg-violet-50 text-violet-600',
  closed: 'bg-slate-50 text-slate-600',
  withdrawn: 'bg-slate-50 text-slate-600',
};

const getAppealStatusStyle = (status) => {
  if (!status) return 'bg-slate-50 text-slate-600';
  return APPEAL_STATUS_MAP[status.toLowerCase()] || 'bg-slate-50 text-slate-600';
};

export default function MyAppealsPage() {
  const { authToken } = useAuth();
  const { appeals, loading, pagination, goToPage, changePageSize } = useAppeals(authToken);
  const [selectedAppeal, setSelectedAppeal] = useState(null);

  return (
    <div className="space-y-4 sm:space-y-6">
      <div>
        <h1 className="text-xl sm:text-2xl font-black text-slate-800">My Appeals</h1>
        <p className="text-slate-400 text-xs sm:text-sm mt-0.5">Track the status of your submitted appeals</p>
      </div>

      <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm overflow-hidden">
        {/* Desktop Table View */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full min-w-[900px]">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-700/50 border-b border-slate-100 dark:border-slate-700">
                {['Appeal #', 'Ticket #', 'Violation', 'Penalty', 'Status', 'Submitted', 'Decision', 'Actions'].map(h => (
                  <th key={h} className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest whitespace-nowrap text-left">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50 dark:divide-slate-700">
              {loading ? (
                <tr><td colSpan={8} className="px-5 py-12 text-center text-slate-400">
                  <p className="font-bold">Loading your appeals...</p>
                </td></tr>
              ) : appeals.length === 0 ? (
                <tr><td colSpan={8} className="px-5 py-12 text-center text-slate-400">
                  <FileText size={32} className="mx-auto mb-3 text-slate-300" />
                  <p className="font-bold">No appeals submitted</p>
                  <p className="text-xs mt-1">Go to Violations to submit an appeal on any open ticket.</p>
                </td></tr>
              ) : (
                appeals.map((a, i) => {
                  const v = a.violation_details || {};
                  return (
                    <tr key={i} className="hover:bg-slate-50/50 transition-colors">
                      <td className="px-5 py-4 font-mono font-bold text-slate-700 text-sm">{a.appeal_number || a.id?.slice(0, 8)}</td>
                      <td className="px-5 py-4 font-mono text-sm text-slate-600">{a.ticket_number || a.violation_ticket_id?.slice(0, 8)}</td>
                      <td className="px-5 py-4 text-sm text-slate-600">{v.violation_type?.replace(/_/g, ' ') || 'N/A'}</td>
                      <td className="px-5 py-4 font-bold text-slate-700 text-sm">{formatCurrency(v.penalty_amount)}</td>
                      <td className="px-5 py-4">
                        <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold ${getAppealStatusStyle(a.status)}`}>
                          {capitalize(a.status || 'submitted')}
                        </span>
                      </td>
                      <td className="px-5 py-4 text-xs text-slate-500 whitespace-nowrap">
                        <div className="flex items-center gap-1">
                          <Clock size={11} /> {a.created_at ? new Date(a.created_at).toLocaleDateString() : 'N/A'}
                        </div>
                      </td>
                      <td className="px-5 py-4">
                        {a.status === 'approved' && <span className="flex items-center gap-1 text-emerald-600 font-bold text-xs"><CheckCircle size={14} /> Granted</span>}
                        {a.status === 'rejected' && <span className="flex items-center gap-1 text-red-600 font-bold text-xs"><XCircle size={14} /> Denied</span>}
                        {a.status === 'submitted' && <span className="flex items-center gap-1 text-amber-600 font-bold text-xs"><AlertTriangle size={14} /> Pending</span>}
                        {a.status === 'under_review' && <span className="flex items-center gap-1 text-blue-600 font-bold text-xs"><Clock size={14} /> In Review</span>}
                        {a.status === 'decision_made' && <span className="flex items-center gap-1 text-purple-600 font-bold text-xs"><CheckCircle size={14} /> {a.decision === 'appeal_granted' ? 'Approved' : 'Denied'}</span>}
                        {!['approved', 'rejected', 'submitted', 'under_review', 'decision_made'].includes(a.status) && <span className="text-xs text-slate-400">{capitalize(a.status)}</span>}
                      </td>
                      <td className="px-5 py-4">
                        <button
                          onClick={() => setSelectedAppeal(a)}
                          className="bg-slate-100 hover:bg-slate-200 text-slate-600 p-2 rounded-lg transition-colors"
                          title="View Details"
                        >
                          <Eye size={15} />
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Mobile Card View - Hidden on desktop */}
        <div className="md:hidden divide-y divide-slate-100 dark:divide-slate-700">
          {loading ? (
            <div className="px-5 py-12 text-center text-slate-400">
              <p className="font-bold">Loading your appeals...</p>
            </div>
          ) : appeals.length === 0 ? (
            <div className="px-5 py-12 text-center text-slate-400">
              <FileText size={32} className="mx-auto mb-3 text-slate-300" />
              <p className="font-bold">No appeals submitted</p>
              <p className="text-xs mt-1">Go to Violations to submit an appeal on any open ticket.</p>
            </div>
          ) : (
            appeals.map((a, i) => {
              const v = a.violation_details || {};
              return (
                <div key={i} className="p-4 space-y-3">
                  {/* Header with Appeal # & Status */}
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1 min-w-0">
                      <p className="font-mono font-bold text-slate-700 dark:text-slate-300 text-sm truncate">
                        {a.appeal_number || a.id?.slice(0, 8)}
                      </p>
                      <p className="text-[10px] text-slate-400 mt-0.5">Ticket: {a.ticket_number || a.violation_ticket_id?.slice(0, 8)}</p>
                    </div>
                    <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold flex-shrink-0 ${getAppealStatusStyle(a.status)}`}>
                      {capitalize(a.status || 'submitted')}
                    </span>
                  </div>

                  {/* Details Grid */}
                  <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100 dark:border-slate-700">
                    <div>
                      <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Violation</p>
                      <p className="text-sm text-slate-600 dark:text-slate-400 mt-0.5">{v.violation_type?.replace(/_/g, ' ') || 'N/A'}</p>
                    </div>
                    <div>
                      <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Penalty</p>
                      <p className="text-sm font-bold text-slate-700 dark:text-slate-300 mt-0.5">{formatCurrency(v.penalty_amount)}</p>
                    </div>
                  </div>

                  {/* Decision Status */}
                  <div className="pt-2 border-t border-slate-100 dark:border-slate-700">
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider mb-1">Decision</p>
                    {a.status === 'approved' && <span className="flex items-center gap-1 text-emerald-600 font-bold text-xs"><CheckCircle size={14} /> Granted</span>}
                    {a.status === 'rejected' && <span className="flex items-center gap-1 text-red-600 font-bold text-xs"><XCircle size={14} /> Denied</span>}
                    {a.status === 'submitted' && <span className="flex items-center gap-1 text-amber-600 font-bold text-xs"><AlertTriangle size={14} /> Pending</span>}
                    {a.status === 'under_review' && <span className="flex items-center gap-1 text-blue-600 font-bold text-xs"><Clock size={14} /> In Review</span>}
                    {a.status === 'decision_made' && <span className="flex items-center gap-1 text-purple-600 font-bold text-xs"><CheckCircle size={14} /> {a.decision === 'appeal_granted' ? 'Approved' : 'Denied'}</span>}
                    {!['approved', 'rejected', 'submitted', 'under_review', 'decision_made'].includes(a.status) && <span className="text-xs text-slate-400">{capitalize(a.status)}</span>}
                  </div>

                  {/* Actions */}
                  <div className="flex gap-2 pt-2">
                    <button
                      onClick={() => setSelectedAppeal(a)}
                      className="flex-1 bg-slate-100 hover:bg-slate-200 dark:bg-slate-700 dark:hover:bg-slate-600 text-slate-600 dark:text-slate-300 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5"
                    >
                      <Eye size={14} /> View Details
                    </button>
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
        <Modal isOpen={!!selectedAppeal} onClose={() => setSelectedAppeal(null)} title={`Appeal Status`}>
          <div className="p-6 space-y-5">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">Status</p>
                <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold ${getAppealStatusStyle(selectedAppeal.status)}`}>
                  {capitalize(selectedAppeal.status || 'submitted')}
                </span>
              </div>
              <div>
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">Appeal #</p>
                <p className="text-sm font-bold text-slate-700">{selectedAppeal.appeal_number || selectedAppeal.id?.slice(0, 8)}</p>
              </div>
            </div>

            <div className="bg-slate-50 rounded-xl p-4 space-y-2">
              <h4 className="font-bold text-slate-800 text-sm flex items-center gap-2"><ShieldAlert size={14} /> Related Violation</h4>
              {selectedAppeal.violation_details ? (
                <div className="grid grid-cols-2 gap-2 text-sm">
                  <p className="text-slate-500">Type:</p><p className="font-bold text-slate-700">{selectedAppeal.violation_details.violation_type?.replace(/_/g, ' ') || 'N/A'}</p>
                  <p className="text-slate-500">Severity:</p><Badge text={selectedAppeal.violation_details.severity_level || 'N/A'} className={getSeverityStyle(selectedAppeal.violation_details.severity_level)} />
                  <p className="text-slate-500">Penalty:</p><p className="font-bold text-red-600">{formatCurrency(selectedAppeal.violation_details.penalty_amount)}</p>
                  <p className="text-slate-500">Status:</p><span className={`px-2 py-0.5 rounded text-[10px] font-bold ${getStatusStyle(selectedAppeal.violation_details.status)}`}>{capitalize(selectedAppeal.violation_details.status)}</span>
                </div>
              ) : (
                <p className="text-sm text-slate-400">Violation details not available</p>
              )}
            </div>

            <div>
              <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">Your Appeal Reason</p>
              <p className="text-sm text-slate-700 font-medium">{selectedAppeal.appeal_reason?.replace(/_/g, ' ') || 'N/A'}</p>
            </div>
            {selectedAppeal.appeal_description && (
              <div>
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">Your Description</p>
                <p className="text-sm text-slate-600 bg-slate-50 rounded-xl p-3">{selectedAppeal.appeal_description}</p>
              </div>
            )}
            {selectedAppeal.decision_reason && (
              <div className="bg-slate-50 rounded-xl p-4">
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">
                  {selectedAppeal.status === 'approved' ? 'Approval Reason' : selectedAppeal.status === 'rejected' ? 'Rejection Reason' : 'Decision Reason'}
                </p>
                <p className="text-sm text-slate-700">{selectedAppeal.decision_reason}</p>
              </div>
            )}
            <p className="text-[10px] text-slate-400">Submitted: {formatDateTime(selectedAppeal.created_at)}</p>
          </div>
        </Modal>
      )}
    </div>
  );
}
