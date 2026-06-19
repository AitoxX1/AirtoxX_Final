import { useState, useEffect, useCallback } from 'react';
import { UserPlus, User, RefreshCw, ShieldAlert, X, HelpCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getFacilityManagers, inviteFacilityManager } from '../api/users';
import { Pagination } from '../components/ui/Pagination';
import { usePermissions } from '../hooks/usePermissions';

export default function FacilityManagersPage({ showToast }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const [managers, setManagers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [pagination, setPagination] = useState({ page: 1, pageSize: 20, total: 0, totalPages: 0 });
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({ email: '', first_name: '', last_name: '', phone: '' });
  const [activeTooltip, setActiveTooltip] = useState(null);

  const fetchManagers = useCallback(async (page = pagination.page, pageSize = pagination.pageSize) => {
    if (!authToken) return;
    setLoading(true);
    try {
      const data = await getFacilityManagers(authToken, page, pageSize);
      setManagers(data.managers || data.results || data.data?.managers || []);
      setPagination({
        page: data.page || page,
        pageSize: data.page_size || pageSize,
        total: data.total || 0,
        totalPages: Math.ceil((data.total || 0) / (data.page_size || pageSize))
      });
    } catch (err) {
      console.error('Error fetching managers:', err);
    } finally { 
      setLoading(false); 
    }
  }, [authToken, pagination.page, pagination.pageSize]);

  useEffect(() => { fetchManagers(); }, [fetchManagers]);

  const handleInvite = async () => {
    try {
      await inviteFacilityManager(authToken, formData);
      showToast?.('Manager invited successfully');
      setShowForm(false);
      setFormData({ email: '', first_name: '', last_name: '', phone: '' });
      fetchManagers();
    } catch (err) { showToast?.(err.message, 'error'); }
  };

  // Help tooltip content
  const tooltipContent = {
    'facility-managers': 'Invite and manage facility managers who monitor sensors and respond to alerts. Managers have read-only access to their assigned facilities.',
    'invite-manager': 'Send an invitation email to a new facility manager. They will receive login credentials via email.'
  };

  const toggleTooltip = (key) => {
    setActiveTooltip(activeTooltip === key ? null : key);
  };

  if (!hasPermission('canCreateUsers')) {
    return (
      <div className="p-8">
        <div className="max-w-2xl mx-auto text-center">
          <div className="bg-red-50 border border-red-200 p-8 rounded-2xl">
            <ShieldAlert size={48} className="text-red-500 mx-auto mb-4" />
            <h2 className="text-xl font-black text-red-900 mb-2">Access Denied</h2>
            <p className="text-red-700">You don't have permission to manage facility managers.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-8 space-y-6">
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <div className="relative">
            <h1 className="text-3xl font-black text-slate-800 flex items-center gap-2">
              Facility Managers
              <button onClick={() => toggleTooltip('facility-managers')} className="text-slate-400 hover:text-emerald-600 transition-colors" title="What is this?">
                <HelpCircle size={18} />
              </button>
            </h1>
            {activeTooltip === 'facility-managers' && (
              <div className="absolute top-10 left-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-72">
                <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                  <X size={14} />
                </button>
                {tooltipContent['facility-managers']}
              </div>
            )}
            <p className="text-slate-400 mt-1">Invite and manage facility managers with read-only access</p>
          </div>
          <button onClick={() => { setFormData({ email: '', first_name: '', last_name: '', phone: '' }); setShowForm(true); }} className="bg-emerald-500 text-white px-4 py-2 rounded-xl font-bold hover:bg-emerald-600 transition-colors flex items-center gap-2">
            <UserPlus size={16} /> Invite Manager
          </button>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center justify-between mb-6">
            <h3 className="font-black text-slate-800">Active Facility Managers</h3>
            <span className="text-xs font-bold text-slate-400 bg-slate-100 px-3 py-1 rounded-full">
              {managers.length} manager{managers.length !== 1 ? 's' : ''}
            </span>
          </div>

          {loading ? (
            <div className="flex items-center justify-center py-12">
              <RefreshCw size={24} className="animate-spin text-slate-400" />
            </div>
          ) : managers.length === 0 ? (
            <div className="text-center py-12">
              <UserPlus size={48} className="text-slate-300 mx-auto mb-4" />
              <h3 className="text-lg font-black text-slate-700 mb-2">No Managers Yet</h3>
              <p className="text-slate-400 text-sm max-w-md mx-auto">
                Invite facility managers to give them read-only access to your facility's monitoring data with limited historical view.
              </p>
              <button onClick={() => setShowForm(true)} className="mt-6 bg-emerald-500 text-white px-6 py-3 rounded-xl font-bold hover:bg-emerald-600 transition-colors inline-flex items-center gap-2">
                <UserPlus size={16} /> Invite Your First Manager
              </button>
            </div>
          ) : (
            <div className="space-y-3">
              {managers.map((mgr) => (
                <div key={mgr.id} className="flex items-center justify-between p-4 border border-slate-100 rounded-xl hover:bg-slate-50 transition-colors">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-emerald-100 rounded-full flex items-center justify-center">
                      <User size={16} className="text-emerald-600" />
                    </div>
                    <div>
                      <p className="font-bold text-slate-800">{mgr.first_name || mgr.last_name ? `${mgr.first_name} ${mgr.last_name}` : mgr.email}</p>
                      <p className="text-xs text-slate-400">{mgr.email}</p>
                      {mgr.phone && <p className="text-xs text-slate-400">{mgr.phone}</p>}
                    </div>
                  </div>
                  <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold ${mgr.is_active !== false ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600'}`}>
                    {mgr.is_active !== false ? 'Active' : 'Inactive'}
                  </span>
                </div>
              ))}
            </div>
          )}
          {/* Pagination */}
          <Pagination 
            pagination={pagination} 
            onPageChange={(page) => fetchManagers(page, pagination.pageSize)}
            onPageSizeChange={(pageSize) => fetchManagers(1, pageSize)}
          />
        </div>
      </div>

      {showForm && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-lg font-black text-slate-800">Invite Manager</h3>
              <button onClick={() => setShowForm(false)} className="text-slate-400 hover:text-slate-600"><X size={20} /></button>
            </div>
            <div className="p-6 space-y-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Email</label>
                <input value={formData.email} onChange={e => setFormData({ ...formData, email: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" placeholder="manager@organization.com" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">First Name</label>
                  <input value={formData.first_name} onChange={e => setFormData({ ...formData, first_name: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Last Name</label>
                  <input value={formData.last_name} onChange={e => setFormData({ ...formData, last_name: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
                </div>
              </div>
              <div className="flex gap-3 pt-4">
                <button onClick={() => setShowForm(false)} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold">Cancel</button>
                <button onClick={handleInvite} className="flex-1 px-4 py-2 bg-emerald-600 text-white rounded-xl font-bold hover:bg-emerald-700">Send Invitation</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
