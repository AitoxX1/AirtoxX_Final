import { useState, useEffect, useRef } from 'react';
import { CheckCircle, XCircle, Eye, Plus, HelpCircle, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useViolations } from '../hooks/useViolations';
import { approveViolation, rejectViolation, createAppeal, createViolation as apiCreateViolation } from '../api/violations';
import { getFacilities } from '../api/facilities';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { Pagination } from '../components/ui/Pagination';
import { getSeverityStyle, getStatusStyle } from '../utils/styles';
import { capitalize, formatCurrency } from '../utils/formatters';
import { usePermissions } from '../hooks/usePermissions';

export default function ViolationsPage({ showToast }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const { violations, setViolations, refetch, pagination, goToPage, changePageSize } = useViolations(authToken);
  const [selectedViolation, setSelectedViolation] = useState(null);
  const [appealModal, setAppealModal] = useState(null);
  const [appealText, setAppealText] = useState('');
  const [showViolationForm, setShowViolationForm] = useState(false);
  const [facilities, setFacilities] = useState([]);
  const [isLoadingFacilities, setIsLoadingFacilities] = useState(false);
  const [isApproving, setIsApproving] = useState(false);
  const [isRejecting, setIsRejecting] = useState(false);
  const [isSubmittingAppeal, setIsSubmittingAppeal] = useState(false);
  const [isCreatingViolation, setIsCreatingViolation] = useState(false);
  const hasFetchedFacilities = useRef(false); // Track if we've already fetched facilities
  const [activeTooltip, setActiveTooltip] = useState(null);
  const [violationFormData, setViolationFormData] = useState({
    facility_id: '', violation_type: 'pm25_exceeded', severity_level: 'minor',
    threshold_percentage: 0, description: '', evidence_data: {},
  });

  const handleApprove = async (id) => {
    if (isApproving) return;
    setIsApproving(true);
    try {
      await approveViolation(authToken, id, 'Approved by EPA Authority');
      setViolations(prev => prev.map(v => v.id === id ? { ...v, status: 'under_review' } : v)); // Changed from 'resolved' to 'under_review'
      showToast?.('Violation approved');
    } catch (err) { 
      showToast?.(err.message || 'Failed to approve violation', 'error'); 
    } finally {
      setIsApproving(false);
    }
  };

  const handleReject = async (id) => {
    if (isRejecting) return;
    setIsRejecting(true);
    try {
      await rejectViolation(authToken, id, 'Insufficient evidence');
      setViolations(prev => prev.map(v => v.id === id ? { ...v, status: 'closed' } : v));
      showToast?.('Violation rejected');
    } catch (err) { 
      showToast?.(err.message || 'Failed to reject violation', 'error'); 
    } finally {
      setIsRejecting(false);
    }
  };

  const handleAppeal = async () => {
    console.log('handleAppeal called', { appealModal, appealText, authToken });
    
    if (!appealModal) {
      console.error('No appeal modal selected');
      showToast?.('Please select a violation to appeal', 'error');
      return;
    }
    
    if (!appealText || !appealText.trim()) {
      console.error('Appeal text is empty');
      showToast?.('Please enter an appeal reason', 'error');
      return;
    }
    
    if (!authToken) {
      console.error('No auth token');
      showToast?.('Authentication required', 'error');
      return;
    }
    
    if (isSubmittingAppeal) {
      console.log('Already submitting, ignoring');
      return;
    }
    
    // Verify violation has required fields
    if (!appealModal.id) {
      console.error('Violation ID is missing');
      showToast?.('Invalid violation data. Please refresh the page.', 'error');
      return;
    }
    
    setIsSubmittingAppeal(true);
    
    // Log violation details for debugging
    console.log('Violation to appeal:', {
      id: appealModal.id,
      ticket_number: appealModal.ticket_number,
      facility_id: appealModal.facility_id,
      facility_name: appealModal.facility_name,
      status: appealModal.status
    });
    
    const appealData = {
      violation_ticket_id: appealModal.id,
      ticket_number: appealModal.ticket_number,
      appeal_reason: appealText,  // Use the actual text, not hardcoded 'other'
      appeal_description: appealText,
    };
    
    console.log('Submitting appeal with data:', appealData);
    
    try {
      const result = await createAppeal(authToken, appealData);
      console.log('Appeal submitted successfully:', result);
      
      // Update violation status in the list
      setViolations(prev => prev.map(v => v.id === appealModal.id ? { ...v, status: 'appealed' } : v));
      showToast?.('Appeal submitted successfully');
      setAppealModal(null);
      setAppealText('');
      // Refresh violations list to get latest data
      refetch();
    } catch (err) { 
      console.error('Appeal submission failed:', err);
      console.error('Error details:', err.response?.data || err.message);
      
      // Show more specific error messages
      const errorMsg = err.response?.data?.error || err.message;
      if (errorMsg.includes('not found')) {
        showToast?.('This violation no longer exists or you don\'t have permission to appeal it. Please refresh the page.', 'error');
        // Refresh the violations list to remove stale data
        refetch();
      } else if (errorMsg.includes('already exists')) {
        showToast?.('You have already appealed this violation', 'error');
      } else if (errorMsg.includes('Permission denied')) {
        showToast?.('You can only appeal violations from your facility', 'error');
      } else {
        showToast?.(errorMsg || 'Failed to submit appeal', 'error');
      }
    } finally {
      setIsSubmittingAppeal(false);
    }
  };

  const handleCreateViolation = async () => {
    if (!violationFormData.facility_id) {
      showToast?.('Please select a facility', 'error');
      return;
    }
    if (isCreatingViolation) return;
    setIsCreatingViolation(true);
    try {
      await apiCreateViolation(authToken, violationFormData);
      showToast?.('Violation created successfully');
      setShowViolationForm(false);
      setViolationFormData({ facility_id: '', violation_type: 'pm25_exceeded', severity_level: 'minor', threshold_percentage: 0, description: '', evidence_data: {} });
      refetch();
    } catch (err) { 
      showToast?.(err.message || 'Failed to create violation', 'error'); 
    } finally {
      setIsCreatingViolation(false);
    }
  };

  const fetchFacilities = async () => {
    if (!authToken || isLoadingFacilities || hasFetchedFacilities.current) return; // Prevent duplicate requests
    
    hasFetchedFacilities.current = true; // Mark as fetched
    setIsLoadingFacilities(true);
    try {
      console.log('Fetching facilities for user:', user?.role, user?.organization_id);
      const data = await getFacilities(authToken);
      console.log('Facilities API response:', data);
      
      // Handle different response formats
      let facilitiesData = [];
      if (Array.isArray(data)) {
        facilitiesData = data;
      } else if (data && Array.isArray(data.results)) {
        facilitiesData = data.results;
      } else if (data && data.data && Array.isArray(data.data)) {
        facilitiesData = data.data;
      } else if (data && data.facilities && Array.isArray(data.facilities)) {
        facilitiesData = data.facilities;
      }
      
      console.log('Processed facilities data:', facilitiesData);
      console.log('Number of facilities found:', facilitiesData.length);
      console.log('Sample facility:', facilitiesData[0]);
      
      // For EPA roles (super_admin, epa_authority, enforcement_officer), show all facilities
      if (user?.role === 'super_admin' || user?.role === 'epa_authority' || user?.role === 'enforcement_officer') {
        setFacilities(facilitiesData);
        console.log('EPA role: showing all facilities');
      } else {
        // For facility roles, filter by organization
        const orgFacilities = facilitiesData.filter(f => f.organization_id === user?.organization_id);
        setFacilities(orgFacilities);
        console.log('Filtered facilities for organization:', orgFacilities.length);
      }
      
      // Only show toast if facilities are empty and we're not in loading state
      if (facilitiesData.length === 0 && !isLoadingFacilities) {
        showToast?.('No facilities found', 'warning');
      }
    } catch (err) { 
      console.error('Error fetching facilities:', err);
      showToast?.(err.message, 'error'); 
    } finally {
      setIsLoadingFacilities(false);
    }
  };

  // Load facilities when component mounts and user has permission to create violations
  useEffect(() => {
    if (hasPermission('canCreateViolations') && authToken && !hasFetchedFacilities.current) {
      // Add a small delay to prevent rapid repeated calls
      const timer = setTimeout(() => {
        fetchFacilities();
      }, 500);
      
      return () => clearTimeout(timer);
    }
  }, [authToken, user?.role, fetchFacilities]); // Note: hasPermission excluded to avoid infinite loop

  const isAuthority = hasPermission('canManageFines');
  const canCreateViolations = hasPermission('canCreateViolations');
  const isOwner = user?.role === 'facility_owner' || user?.role === 'facility_manager';
  const tableViolations = violations; // Show all violations for all users

  // Help tooltip content for each section
  const tooltipContent = {
    'violations-list': 'All violations detected across facilities. Shows status, severity, and fine amounts.',
    'open-status': 'New violations awaiting review by EPA Authority or Enforcement Officer.',
    'under-review': 'Violations approved and fines issued, awaiting payment from facility owner.',
    'appealed': 'Facility owner has disputed the violation. Awaiting appeal decision.',
    'resolved': 'Violations that have been fully paid and closed.',
    'closed': 'Violations rejected or dismissed without penalty.'
  };

  const toggleTooltip = (key) => {
    setActiveTooltip(activeTooltip === key ? null : key);
  };

  return (
    <div className="space-y-4 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="relative">
          <h1 className="text-xl sm:text-2xl font-black text-slate-800 flex items-center gap-2">
            {isAuthority ? 'Enforcement Registry' : 'My Compliance Log'}
            <button onClick={() => toggleTooltip('violations-list')} className="text-slate-400 hover:text-red-600 transition-colors" title="What is this?">
              <HelpCircle size={18} />
            </button>
          </h1>
          {activeTooltip === 'violations-list' && (
            <div className="absolute top-10 left-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-72">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['violations-list']}
            </div>
          )}
          <p className="text-slate-400 text-xs sm:text-sm mt-0.5">Track and manage environmental violation tickets</p>
        </div>
        {canCreateViolations && (
          <button 
            onClick={() => { setShowViolationForm(true); }} 
            className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-xl font-bold text-sm flex items-center gap-2 transition-colors"
          >
            <Plus size={16} />
            Add Violation
          </button>
        )}
      </div>

      <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm overflow-hidden">
        {/* Desktop Table View */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full min-w-[800px]">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-700/50 border-b border-slate-100 dark:border-slate-700">
                {['Ticket', 'Facility', 'Type', 'Severity', 'Fine'].map(h => (
                  <th key={h} className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest whitespace-nowrap">{h}</th>
                ))}
                <th className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest whitespace-nowrap relative">
                  Status
                  <button onClick={() => toggleTooltip('status-header')} className="ml-1 inline-block text-slate-400 hover:text-red-600 transition-colors" title="What is this?">
                    <HelpCircle size={12} />
                  </button>
                  {activeTooltip === 'status-header' && (
                    <div className="absolute top-8 right-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-64">
                      <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                        <X size={14} />
                      </button>
                      <div className="space-y-2">
                        <p><strong>Open:</strong> Awaiting review</p>
                        <p><strong>Under Review:</strong> Approved, awaiting payment</p>
                        <p><strong>Appealed:</strong> Disputed by facility</p>
                        <p><strong>Resolved:</strong> Fully paid and closed</p>
                        <p><strong>Closed:</strong> Rejected/dismissed</p>
                      </div>
                    </div>
                  )}
                </th>
                <th className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest whitespace-nowrap">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50 dark:divide-slate-700">
              {tableViolations.length === 0 ? (
                <tr><td colSpan={7} className="px-5 py-12 text-center text-slate-400">
                  <CheckCircle size={32} className="mx-auto mb-3 text-emerald-300" />
                  <p className="font-bold">All clear</p>
                  <p className="text-xs mt-1">No violations to display</p>
                </td></tr>
              ) : (
                tableViolations.map((row, i) => (
                  <tr key={i} className="hover:bg-slate-50/50 dark:hover:bg-slate-700/30 transition-colors">
                    <td className="px-5 py-4 font-mono font-bold text-slate-700 dark:text-slate-300 text-sm">{row.ticket_number || `#${row.id?.slice(0, 8)}`}</td>
                    <td className="px-5 py-4">
                      <p className="font-bold text-slate-700 dark:text-slate-300 text-sm">{row.facility_name || 'Unknown'}</p>
                      <p className="text-[10px] text-slate-400">{row.zone || 'Industrial Zone'}</p>
                    </td>
                    <td className="px-5 py-4 text-sm text-slate-600 dark:text-slate-400">{capitalize(row.violation_type) || 'PM2.5'}</td>
                    <td className="px-5 py-4">
                      <Badge text={row.severity_level || 'High'} className={getSeverityStyle(row.severity_level || 'High')} />
                    </td>
                    <td className="px-5 py-4 font-bold text-slate-700 dark:text-slate-300 text-sm whitespace-nowrap">{formatCurrency(row.penalty_amount)}</td>
                    <td className="px-5 py-4">
                      <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold whitespace-nowrap ${getStatusStyle(row.status)}`}>{capitalize(row.status)}</span>
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex gap-2">
                        <button onClick={() => setSelectedViolation(row)} className="bg-slate-100 hover:bg-slate-200 dark:bg-slate-700 dark:hover:bg-slate-600 text-slate-600 dark:text-slate-300 p-2 rounded-lg transition-colors" title="View">
                          <Eye size={15} />
                        </button>
                        {isAuthority && row.status === 'open' && (
                          <>
                            <button 
                              onClick={() => handleApprove(row.id)} 
                              disabled={isApproving}
                              className={`bg-emerald-500 hover:bg-emerald-600 text-white p-2 rounded-lg transition-colors ${isApproving ? 'opacity-50 cursor-not-allowed' : ''}`}
                              title="Approve"
                            >
                              {isApproving ? '...' : <CheckCircle size={15} />}
                            </button>
                            <button 
                              onClick={() => handleReject(row.id)} 
                              disabled={isRejecting}
                              className={`bg-slate-100 hover:bg-red-500 hover:text-white text-slate-500 p-2 rounded-lg transition-colors ${isRejecting ? 'opacity-50 cursor-not-allowed' : ''}`}
                              title="Reject"
                            >
                              {isRejecting ? '...' : <XCircle size={15} />}
                            </button>
                          </>
                        )}
                        {isOwner && row.status === 'open' && (
                          <button 
                            onClick={() => { setAppealModal(row); setAppealText(''); }} 
                            disabled={row.status === 'appealed'} 
                            className="bg-emerald-50 hover:bg-emerald-100 dark:bg-emerald-900/20 dark:hover:bg-emerald-900/30 disabled:opacity-40 disabled:cursor-not-allowed text-emerald-600 px-3 py-1.5 rounded-lg font-bold text-xs transition-colors"
                            title={row.status === 'appealed' ? 'Already appealed' : 'Submit an appeal'}
                          >
                            {row.status === 'appealed' ? '✓ Appealed' : 'Appeal'}
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Mobile Card View */}
        <div className="md:hidden divide-y divide-slate-100 dark:divide-slate-700">
          {tableViolations.length === 0 ? (
            <div className="px-5 py-12 text-center text-slate-400">
              <CheckCircle size={32} className="mx-auto mb-3 text-emerald-300" />
              <p className="font-bold">All clear</p>
              <p className="text-xs mt-1">No violations to display</p>
            </div>
          ) : (
            tableViolations.map((row, i) => (
              <div key={i} className="p-4 space-y-3">
                {/* Header with Ticket & Status */}
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <p className="font-mono font-bold text-slate-700 dark:text-slate-300 text-sm truncate">
                      {row.ticket_number || `#${row.id?.slice(0, 8)}`}
                    </p>
                    <p className="font-bold text-slate-700 dark:text-slate-300 text-sm mt-1">
                      {row.facility_name || 'Unknown'}
                    </p>
                    <p className="text-[10px] text-slate-400">{row.zone || 'Industrial Zone'}</p>
                  </div>
                  <div className="flex flex-col items-end gap-2 flex-shrink-0">
                    <Badge text={row.severity_level || 'High'} className={getSeverityStyle(row.severity_level || 'High')} />
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${getStatusStyle(row.status)}`}>
                      {capitalize(row.status)}
                    </span>
                  </div>
                </div>

                {/* Details Grid */}
                <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100 dark:border-slate-700">
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Type</p>
                    <p className="text-sm text-slate-600 dark:text-slate-400 mt-0.5">{capitalize(row.violation_type) || 'PM2.5'}</p>
                  </div>
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Fine</p>
                    <p className="text-sm font-bold text-slate-700 dark:text-slate-300 mt-0.5">{formatCurrency(row.penalty_amount)}</p>
                  </div>
                </div>

                {/* Actions */}
                <div className="flex gap-2 pt-2">
                  <button 
                    onClick={() => setSelectedViolation(row)} 
                    className="flex-1 bg-slate-100 hover:bg-slate-200 dark:bg-slate-700 dark:hover:bg-slate-600 text-slate-600 dark:text-slate-300 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5"
                  >
                    <Eye size={14} /> View
                  </button>
                  {isAuthority && row.status === 'open' && (
                    <>
                      <button 
                        onClick={() => handleApprove(row.id)} 
                        disabled={isApproving}
                        className={`flex-1 bg-emerald-500 hover:bg-emerald-600 text-white py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5 ${isApproving ? 'opacity-50 cursor-not-allowed' : ''}`}
                      >
                        {isApproving ? '...' : <><CheckCircle size={14} /> Approve</>}
                      </button>
                      <button 
                        onClick={() => handleReject(row.id)} 
                        disabled={isRejecting}
                        className={`flex-1 bg-slate-100 hover:bg-red-500 hover:text-white text-slate-500 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5 ${isRejecting ? 'opacity-50 cursor-not-allowed' : ''}`}
                      >
                        {isRejecting ? '...' : <><XCircle size={14} /> Reject</>}
                      </button>
                    </>
                  )}
                  {isOwner && row.status === 'open' && (
                    <button 
                      onClick={() => { setAppealModal(row); setAppealText(''); }} 
                      disabled={row.status === 'appealed'} 
                      className="flex-1 bg-emerald-50 hover:bg-emerald-100 dark:bg-emerald-900/20 dark:hover:bg-emerald-900/30 disabled:opacity-40 disabled:cursor-not-allowed text-emerald-600 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5"
                    >
                      {row.status === 'appealed' ? '✓ Appealed' : 'Appeal'}
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
      
      {/* Pagination */}
      <Pagination 
        pagination={pagination} 
        onPageChange={goToPage}
        onPageSizeChange={changePageSize}
      />

    {/* Violation Form Modal */}
    {showViolationForm && (
        <Modal 
          isOpen={showViolationForm} 
          onClose={() => { setShowViolationForm(false); setViolationFormData({ facility_id: '', violation_type: 'pm25_exceeded', severity_level: 'minor', threshold_percentage: 0, description: '', evidence_data: {} }); }}
          title="Create New Violation"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-1">Facility *</label>
              <select
                value={violationFormData.facility_id}
                onChange={(e) => setViolationFormData({...violationFormData, facility_id: e.target.value})}
                className="w-full border border-slate-200 rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-red-500"
              >
                <option value="">Select a facility</option>
                {facilities.map(f => (
                  <option key={f.id} value={f.id}>{f.name} - {f.zone}</option>
                ))}
              </select>
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-1">Violation Type</label>
                <select
                  value={violationFormData.violation_type}
                  onChange={(e) => setViolationFormData({...violationFormData, violation_type: e.target.value})}
                  className="w-full border border-slate-200 rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-red-500"
                >
                  <option value="pm25_exceeded">PM2.5 Exceeded</option>
                  <option value="co2_exceeded">CO2 Exceeded</option>
                  <option value="chemical_leak">Chemical Leak</option>
                </select>
              </div>
              
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-1">Severity Level</label>
                <select
                  value={violationFormData.severity_level}
                  onChange={(e) => setViolationFormData({...violationFormData, severity_level: e.target.value})}
                  className="w-full border border-slate-200 rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-red-500"
                >
                  <option value="minor">Minor</option>
                  <option value="moderate">Moderate</option>
                  <option value="major">Major</option>
                  <option value="critical">Critical</option>
                </select>
              </div>
            </div>
            
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-1">Threshold Percentage (%)</label>
              <input
                type="number"
                value={violationFormData.threshold_percentage}
                onChange={(e) => setViolationFormData({...violationFormData, threshold_percentage: parseFloat(e.target.value) || 0})}
                className="w-full border border-slate-200 rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-red-500"
                min="0"
                max="100"
              />
            </div>
            
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-1">Description</label>
              <textarea
                value={violationFormData.description}
                onChange={(e) => setViolationFormData({...violationFormData, description: e.target.value})}
                className="w-full border border-slate-200 rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-red-500 h-24 resize-none"
                placeholder="Provide details about the violation..."
              />
            </div>
            
            <div className="flex justify-end gap-3 pt-4">
              <button 
                onClick={() => { setShowViolationForm(false); setViolationFormData({ facility_id: '', violation_type: 'pm25_exceeded', severity_level: 'minor', threshold_percentage: 0, description: '', evidence_data: {} }); }}
                className="border border-slate-200 text-slate-600 px-4 py-2 rounded-xl font-bold hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
              <button 
                onClick={handleCreateViolation}
                className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-xl font-bold"
              >
                Create Violation
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Violation Detail Modal */}
      {selectedViolation && (
        <Modal 
          isOpen={!!selectedViolation} 
          onClose={() => setSelectedViolation(null)}
          title="Violation Details"
        >
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-1">Ticket Number</label>
                <p className="text-slate-600">{selectedViolation.ticket_number || selectedViolation.id}</p>
              </div>
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-1">Status</label>
                <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold whitespace-nowrap ${getStatusStyle(selectedViolation.status)}`}>
                  {capitalize(selectedViolation.status)}
                </span>
              </div>
            </div>
            
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-1">Facility</label>
              <p className="text-slate-600">{selectedViolation.facility_name || 'N/A'}</p>
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-1">Violation Type</label>
                <p className="text-slate-600">{capitalize(selectedViolation.violation_type || 'N/A')}</p>
              </div>
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-1">Severity Level</label>
                <Badge text={selectedViolation.severity_level || 'N/A'} className={getSeverityStyle(selectedViolation.severity_level || 'N/A')} />
              </div>
            </div>
            
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-1">Description</label>
              <p className="text-slate-600">{selectedViolation.description || 'No description provided'}</p>
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-1">Penalty Amount</label>
                <p className="text-slate-600 font-bold">{formatCurrency(selectedViolation.penalty_amount)}</p>
              </div>
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-1">Created Date</label>
                <p className="text-slate-600">{new Date(selectedViolation.created_at).toLocaleDateString()}</p>
              </div>
            </div>
            
            <div className="flex justify-end pt-4">
              <button 
                onClick={() => setSelectedViolation(null)}
                className="border border-slate-200 text-slate-600 px-4 py-2 rounded-xl font-bold hover:bg-slate-50 transition-colors"
              >
                Close
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Appeal Modal */}
      {appealModal && (
        <Modal 
          isOpen={!!appealModal} 
          onClose={() => { setAppealModal(null); setAppealText(''); }}
          title="Submit Appeal"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-1">Ticket Number</label>
              <p className="text-slate-600">{appealModal.ticket_number || appealModal.id}</p>
            </div>
            
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-1">Reason for Appeal</label>
              <textarea
                value={appealText}
                onChange={(e) => setAppealText(e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-red-500 h-24 resize-none"
                placeholder="Explain why you're appealing this violation..."
              />
            </div>
            
            <div className="flex justify-end gap-3 pt-4">
              <button 
                onClick={() => { setAppealModal(null); setAppealText(''); }}
                className="border border-slate-200 text-slate-600 px-4 py-2 rounded-xl font-bold hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
              <button 
                onClick={handleAppeal}
                disabled={isSubmittingAppeal || !appealText.trim()}
                className={`bg-emerald-600 hover:bg-emerald-700 text-white px-4 py-2 rounded-xl font-bold ${isSubmittingAppeal ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                {isSubmittingAppeal ? 'Submitting...' : 'Submit Appeal'}
              </button>
            </div>
          </div>
        </Modal>
    )}
  </div>
);
}