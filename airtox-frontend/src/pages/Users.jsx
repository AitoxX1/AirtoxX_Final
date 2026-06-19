import { useState, useEffect, useCallback } from 'react';
import { UserPlus, ShieldCheck, Edit3, Trash2, Mail, Phone, MapPin, Building, HelpCircle, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getAllUsers, createUser, updateUser, deleteUser } from '../api/users';
import { getAllOrganizations } from '../api/organizations';
import { getFacilities } from '../api/facilities';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { Pagination } from '../components/ui/Pagination';
import { usePermissions } from '../hooks/usePermissions';

export default function UsersPage({ showToast }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [pagination, setPagination] = useState({ page: 1, pageSize: 20, total: 0, totalPages: 0 });
  const [showForm, setShowForm] = useState(false);
  const [editingUser, setEditingUser] = useState(null);
  const [organizations, setOrganizations] = useState([]);
  const [facilities, setFacilities] = useState([]);
  const [formData, setFormData] = useState({
    email: '', first_name: '', last_name: '', password: '', role: 'facility_manager', organization_id: '', organization_name: '', facility_id: '', facility_name: '',
  });
  const [activeTooltip, setActiveTooltip] = useState(null);

  const fetchUsers = useCallback(async (page = pagination.page, pageSize = pagination.pageSize) => {
    if (!authToken) return;
    setLoading(true);
    try {
      const data = await getAllUsers(authToken, { page, pageSize });
      setUsers(data.users || data.results || data.data?.users || []);
      setPagination({
        page: data.page || page,
        pageSize: data.page_size || pageSize,
        total: data.total || 0,
        totalPages: Math.ceil((data.total || 0) / (data.page_size || pageSize))
      });
    } catch (err) {
      console.error('Error fetching users:', err);
      showToast?.('Failed to load users', 'error');
    } finally {
      setLoading(false);
    }
  }, [authToken, pagination.page, pagination.pageSize, showToast]);

  const fetchOrganizations = useCallback(async () => {
    if (!authToken) return;
    try {
      const data = await getAllOrganizations(authToken);
      setOrganizations(data.organizations || data.results || data.data?.organizations || []);
    } catch (err) {
      console.error('Error fetching organizations:', err);
      showToast?.('Failed to load organizations', 'error');
    }
  }, [authToken, showToast]);

  const fetchFacilities = useCallback(async () => {
    if (!authToken || !formData.organization_id) return;
    try {
      const data = await getFacilities(authToken);
      let facilitiesData = [];
      if (Array.isArray(data)) {
        facilitiesData = data;
      } else if (data && Array.isArray(data.results)) {
        facilitiesData = data.results;
      } else if (data && data.data && Array.isArray(data.data)) {
        facilitiesData = data.data;
      }
      // Filter facilities by selected organization
      const orgFacilities = facilitiesData.filter(f => f.organization_id === formData.organization_id);
      setFacilities(orgFacilities);
    } catch (err) {
      console.error('Error fetching facilities:', err);
      showToast?.('Failed to load facilities', 'error');
    }
  }, [authToken, formData.organization_id, showToast]);

  useEffect(() => { fetchUsers(); }, [fetchUsers]);
  useEffect(() => { fetchOrganizations(); }, [fetchOrganizations]);
  useEffect(() => { fetchFacilities(); }, [fetchFacilities]);

  const handleSave = async () => {
    try {
      if (editingUser) {
        await updateUser(authToken, editingUser.id, formData);
        showToast?.('User updated');
      } else {
        await createUser(authToken, { ...formData });
        showToast?.('User created');
      }
      setShowForm(false);
      setEditingUser(null);
      fetchUsers();
    } catch (err) { showToast?.(err.message, 'error'); }
  };

  const handleDelete = async (userId, userEmail) => {
    if (!window.confirm(`Are you sure you want to delete user ${userEmail}? This action cannot be undone.`)) {
      return;
    }
    try {
      await deleteUser(authToken, userId);
      showToast?.('User deleted successfully');
      fetchUsers();
    } catch (err) { 
      showToast?.(err.message || 'Failed to delete user', 'error'); 
    }
  };

  // Help tooltip content for each section
  const tooltipContent = {
    'user-management': 'Manage all system users across different roles. Create, edit, or remove user accounts and assign permissions.',
    'roles': {
      'super_admin': 'Full system access - manage organizations, users, settings',
      'epa_authority': 'Regulatory oversight - review violations, approve fines, manage appeals',
      'enforcement_officer': 'Field enforcement - create violations, inspect facilities',
      'facility_owner': 'Owns organization - manages facilities, pays fines, submits appeals',
      'facility_manager': 'Operates facility - monitors sensors, responds to alerts'
    },
    'actions': {
      'edit': 'Update user details, role, or organization assignment',
      'delete': 'Remove user account (cannot be undone)'
    }
  };

  const toggleTooltip = (key) => {
    setActiveTooltip(activeTooltip === key ? null : key);
  };

  return (
    <div className="space-y-4 sm:space-y-6">
      <div className="flex items-center justify-between">
        <div className="relative">
          <h1 className="text-xl sm:text-2xl font-black text-slate-800 flex items-center gap-2">
            User Management
            <button onClick={() => toggleTooltip('user-management')} className="text-slate-400 hover:text-blue-600 transition-colors" title="What is this?">
              <HelpCircle size={18} />
            </button>
          </h1>
          {activeTooltip === 'user-management' && (
            <div className="absolute top-10 left-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-72">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['user-management']}
            </div>
          )}
          <p className="text-slate-400 text-sm mt-0.5">Manage all system users and their roles</p>
        </div>
        {hasPermission('canCreateUsers') && (
          <button onClick={() => { setEditingUser(null); setFormData({ email: '', first_name: '', last_name: '', password: '', role: 'facility_manager', organization_id: '', organization_name: '', facility_id: '', facility_name: '' }); setShowForm(true); }} className="bg-blue-600 text-white px-4 py-2.5 rounded-xl font-bold text-sm hover:bg-blue-700 flex items-center gap-2">
            <UserPlus size={16} /> Create User
          </button>
        )}
      </div>

      <div className="bg-white rounded-2xl border border-slate-100 shadow-sm">
        {users.length === 0 ? (
          <div className="text-center py-12">
            <ShieldCheck size={48} className="text-slate-200 mx-auto mb-4" />
            <p className="text-slate-400 font-bold">No users found</p>
          </div>
        ) : (
          <>
            {/* Desktop Table View - Hidden on mobile */}
            <div className="hidden md:block overflow-x-auto">
              <table className="w-full min-w-[800px]">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-100">
                    {['Name', 'Email', 'Role', 'Organization', 'Status', 'Actions'].map(h => (
                      <th key={h} className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest text-left">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-50">
                  {users.map((u, i) => (
                    <tr key={i} className="hover:bg-slate-50/50 transition-colors">
                      <td className="px-5 py-4">
                        <p className="font-bold text-slate-700 text-sm">{u.first_name ? `${u.first_name} ${u.last_name || ''}` : 'N/A'}</p>
                      </td>
                      <td className="px-5 py-4 text-sm text-slate-600">{u.email}</td>
                      <td className="px-5 py-4">
                        <Badge text={u.role?.replace(/_/g, ' ') || 'N/A'} className="bg-blue-100 text-blue-600" />
                      </td>
                      <td className="px-5 py-4 text-sm text-slate-600">{u.organization_name || 'N/A'}</td>
                      <td className="px-5 py-4">
                        <Badge text={u.is_active ? 'Active' : 'Inactive'} className={u.is_active ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600'} />
                      </td>
                      <td className="px-5 py-4">
                        <div className="flex gap-2">
                          <button onClick={() => { setEditingUser(u); setFormData({ email: u.email, first_name: u.first_name || '', last_name: u.last_name || '', password: '', role: u.role, organization_id: u.organization_id || '', organization_name: u.organization_name || '', facility_id: u.facility_id || '', facility_name: u.facility_name || '' }); setShowForm(true); }} className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg"><Edit3 size={15} /></button>
                          <button onClick={() => handleDelete(u.id, u.email)} className="p-2 text-red-500 hover:bg-red-50 rounded-lg" title="Delete User"><Trash2 size={15} /></button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Mobile Card View - Hidden on desktop */}
            <div className="md:hidden divide-y divide-slate-100">
              {users.map((u, i) => (
                <div key={i} className="p-4 space-y-3">
                  {/* Header with Name & Status */}
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1 min-w-0">
                      <p className="font-bold text-slate-700 text-sm truncate">
                        {u.first_name ? `${u.first_name} ${u.last_name || ''}` : 'N/A'}
                      </p>
                      <p className="text-sm text-slate-600 mt-0.5">{u.email}</p>
                    </div>
                    <Badge text={u.is_active ? 'Active' : 'Inactive'} className={u.is_active ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600'} />
                  </div>

                  {/* Details Grid */}
                  <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100">
                    <div>
                      <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Role</p>
                      <Badge text={u.role?.replace(/_/g, ' ') || 'N/A'} className="bg-blue-100 text-blue-600 mt-1" />
                    </div>
                    <div>
                      <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Organization</p>
                      <p className="text-sm text-slate-600 mt-1">{u.organization_name || 'N/A'}</p>
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex gap-2 pt-2">
                    <button onClick={() => { setEditingUser(u); setFormData({ email: u.email, first_name: u.first_name || '', last_name: u.last_name || '', password: '', role: u.role, organization_id: u.organization_id || '', organization_name: u.organization_name || '', facility_id: u.facility_id || '', facility_name: u.facility_name || '' }); setShowForm(true); }} className="flex-1 p-2 text-blue-600 hover:bg-blue-50 rounded-lg flex items-center justify-center gap-1.5">
                      <Edit3 size={15} /> Edit
                    </button>
                    <button onClick={() => handleDelete(u.id, u.email)} className="flex-1 p-2 text-red-500 hover:bg-red-50 rounded-lg flex items-center justify-center gap-1.5" title="Delete User">
                      <Trash2 size={15} /> Delete
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {/* Pagination */}
            <Pagination 
              pagination={pagination} 
              onPageChange={(page) => fetchUsers(page, pagination.pageSize)}
              onPageSizeChange={(pageSize) => fetchUsers(1, pageSize)}
            />
          </>
        )}
      </div>

      {showForm && (
        <Modal isOpen={showForm} onClose={() => { setShowForm(false); setEditingUser(null); }} title={editingUser ? 'Edit User' : 'Create User'}>
          <div className="p-6 space-y-4">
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
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Email</label>
              <input value={formData.email} onChange={e => setFormData({ ...formData, email: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
            </div>
            {!editingUser && (
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Password</label>
                <input type="password" value={formData.password} onChange={e => setFormData({ ...formData, password: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
              </div>
            )}
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Role</label>
              <select value={formData.role} onChange={e => setFormData({ ...formData, role: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm">
                <option value="facility_manager">Facility Manager</option>
                <option value="facility_owner">Facility Owner</option>
                <option value="epa_authority">EPA Authority</option>
                <option value="enforcement_officer">Enforcement Officer</option>
                <option value="super_admin">Super Admin</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Organization</label>
              <select value={formData.organization_id} onChange={e => {
                const selectedOrg = organizations.find(org => org.id === e.target.value);
                setFormData({ 
                  ...formData, 
                  organization_id: e.target.value, 
                  organization_name: selectedOrg ? selectedOrg.name : '' 
                });
              }} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm">
                <option value="">Select Organization</option>
                {organizations.map(org => (
                  <option key={org.id} value={org.id}>{org.name}</option>
                ))}
              </select>
            </div>
            {(formData.role === 'facility_owner' || formData.role === 'facility_manager') && formData.organization_id && (
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Facility (Optional)</label>
                <select value={formData.facility_id} onChange={e => {
                  const selectedFacility = facilities.find(fac => fac.id === e.target.value);
                  setFormData({ 
                    ...formData, 
                    facility_id: e.target.value, 
                    facility_name: selectedFacility ? selectedFacility.name : '' 
                  });
                }} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm">
                  <option value="">Select Facility (Optional)</option>
                  {facilities.map(fac => (
                    <option key={fac.id} value={fac.id}>{fac.name}</option>
                  ))}
                </select>
              </div>
            )}
            <div className="flex gap-3 pt-4">
              <button onClick={() => { setShowForm(false); setEditingUser(null); }} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold">Cancel</button>
              <button onClick={handleSave} className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-xl font-bold hover:bg-blue-700">
                {editingUser ? 'Update' : 'Create'}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}