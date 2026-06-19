import React, { useState, useEffect } from 'react';
import { getAllPermissions, getRolePermissions, updateRolePermissions, getPermissionAuditLogs, seedPermissions } from '../api/permissions';
import { useAuth } from '../context/AuthContext';
import { Modal } from '../components/ui/Modal';
import { Shield, Check, X, History, Save, RefreshCw, AlertTriangle } from 'lucide-react';

const RolePermissions = () => {
  const { authToken, user } = useAuth();
  const [allPermissions, setAllPermissions] = useState([]);
  const [rolePermissions, setRolePermissions] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showAuditModal, setShowAuditModal] = useState(false);
  const [editedPermissions, setEditedPermissions] = useState({});
  const [hasChanges, setHasChanges] = useState(false);
  const [message, setMessage] = useState({ type: '', text: '' });
  const [seeding, setSeeding] = useState(false);

  // Permission categories for organized display
  const permissionCategories = [
    'User Management',
    'Facility Management',
    'Zone Management',
    'Enforcement',
    'Telemetry',
    'Alerts',
    'Data & Reports',
    'System'
  ];

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [permsData, rolesData] = await Promise.all([
        getAllPermissions(authToken),
        getRolePermissions(authToken)
      ]);

      setAllPermissions(permsData.permissions || []);
      setRolePermissions(rolesData.data || []);
      
      // Initialize edited permissions state
      const initialEdited = {};
      rolesData.data.forEach(role => {
        initialEdited[role.role] = new Set(role.permissions);
      });
      setEditedPermissions(initialEdited);
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to load permissions' });
    } finally {
      setLoading(false);
    }
  };

  const loadAuditLogs = async () => {
    try {
      const data = await getPermissionAuditLogs(authToken, 1, 50);
      setAuditLogs(data.data || []);
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to load audit logs' });
    }
  };

  const handleSeedPermissions = async () => {
    setSeeding(true);
    setMessage({ type: '', text: '' });
    try {
      const result = await seedPermissions(authToken);
      setMessage({ type: 'success', text: result.message || 'Default permissions seeded successfully!' });
      await fetchData(); // Reload the page data
    } catch (err) {
      setMessage({ type: 'error', text: err.message || 'Failed to seed permissions' });
    } finally {
      setSeeding(false);
    }
  };

  const togglePermission = (role, permissionId) => {
    setEditedPermissions(prev => {
      const updated = new Set(prev[role]);
      if (updated.has(permissionId)) {
        updated.delete(permissionId);
      } else {
        updated.add(permissionId);
      }
      
      const newEdited = { ...prev, [role]: updated };
      setEditedPermissions(newEdited);
      setHasChanges(true);
      
      return newEdited;
    });
  };

  const toggleAllPermissions = (role, enable) => {
    setEditedPermissions(prev => {
      const newSet = enable ? new Set(allPermissions.map(p => p.id)) : new Set();
      const newEdited = { ...prev, [role]: newSet };
      setEditedPermissions(newEdited);
      setHasChanges(true);
      return newEdited;
    });
  };

  const saveRolePermissions = async (role) => {
    setSaving(true);
    setMessage({ type: '', text: '' });
    
    try {
      const permissionsArray = Array.from(editedPermissions[role] || []);
      
      await updateRolePermissions(authToken, role, {
        permissions: permissionsArray,
        reason: `Updated via admin panel by ${user.first_name} ${user.last_name}`
      });

      setMessage({ type: 'success', text: `Permissions updated for ${role}` });
      setHasChanges(false);
      fetchData(); // Refresh data
    } catch (err) {
      setMessage({ type: 'error', text: err.message || 'Failed to save permissions' });
    } finally {
      setSaving(false);
    }
  };

  const getRoleColor = (role) => {
    const colors = {
      super_admin: 'bg-purple-100 text-purple-800 border-purple-300',
      epa_authority: 'bg-blue-100 text-blue-800 border-blue-300',
      enforcement_officer: 'bg-green-100 text-green-800 border-green-300',
      facility_owner: 'bg-orange-100 text-orange-800 border-orange-300',
      facility_manager: 'bg-gray-100 text-gray-800 border-gray-300'
    };
    return colors[role] || 'bg-gray-100 text-gray-800 border-gray-300';
  };

  const getPermissionCount = (role) => {
    return (editedPermissions[role] || new Set()).size;
  };

  const handleOpenAuditModal = () => {
    loadAuditLogs();
    setShowAuditModal(true);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-red-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-800 flex items-center gap-2">
            <Shield className="w-7 h-7 text-red-600" />
            Role Permissions Management
          </h1>
          <p className="text-slate-500 mt-1">Configure permissions for each user role</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleOpenAuditModal}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 rounded-xl hover:bg-slate-50 transition-colors"
          >
            <History className="w-4 h-4" />
            Audit Log
          </button>
          <button
            onClick={fetchData}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 rounded-xl hover:bg-slate-50 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>
      </div>

      {/* Message */}
      {message.text && (
        <div className={`p-4 rounded-xl border ${
          message.type === 'success' ? 'bg-green-50 border-green-200 text-green-800' :
          message.type === 'error' ? 'bg-red-50 border-red-200 text-red-800' :
          'bg-blue-50 border-blue-200 text-blue-800'
        }`}>
          {message.text}
        </div>
      )}

      {/* Roles Grid - or Empty State */}
      {rolePermissions.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center">
          <Shield className="w-16 h-16 mx-auto mb-4 text-slate-300" />
          <h2 className="text-xl font-bold text-slate-700 mb-2">No Role Permissions Configured</h2>
          <p className="text-slate-500 mb-6 max-w-md mx-auto">
            The permission system hasn't been initialized yet. Click the button below to seed the default role permissions into the database.
          </p>
          <button
            onClick={handleSeedPermissions}
            disabled={seeding}
            className="inline-flex items-center gap-2 px-6 py-3 bg-red-600 text-white rounded-xl hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-semibold text-lg"
          >
            <RefreshCw className={`w-5 h-5 ${seeding ? 'animate-spin' : ''}`} />
            {seeding ? 'Seeding...' : 'Initialize Default Permissions'}
          </button>
        </div>
      ) : (
        <div className="grid gap-6">"
          {rolePermissions.map(roleData => (
            <div key={roleData.role} className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
              {/* Role Header */}
              <div className="p-6 border-b border-slate-100 bg-slate-50">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <span className={`px-3 py-1 rounded-full text-sm font-bold border ${getRoleColor(roleData.role)}`}>
                      {roleData.role_display_name}
                    </span>
                    {roleData.is_system_role && (
                      <span className="text-xs text-slate-500 bg-slate-200 px-2 py-1 rounded">
                        System Role
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-sm text-slate-600">
                      {getPermissionCount(roleData.role)} / {allPermissions.length} permissions
                    </span>
                    <div className="flex gap-2">
                      <button
                        onClick={() => toggleAllPermissions(roleData.role, true)}
                        className="text-xs px-3 py-1 bg-blue-100 text-blue-700 rounded-lg hover:bg-blue-200 transition-colors"
                      >
                        Enable All
                      </button>
                      <button
                        onClick={() => toggleAllPermissions(roleData.role, false)}
                        className="text-xs px-3 py-1 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
                      >
                        Disable All
                      </button>
                    </div>
                  </div>
                </div>
                <p className="text-sm text-slate-600">{roleData.description}</p>
              </div>

              {/* Permissions Grid */}
              <div className="p-6">
                <div className="space-y-6">
                  {permissionCategories.map(category => {
                    const categoryPermissions = allPermissions.filter(p => p.category === category);
                    if (categoryPermissions.length === 0) return null;

                    return (
                      <div key={category}>
                        <h3 className="text-sm font-bold text-slate-700 uppercase tracking-wider mb-3">
                          {category}
                        </h3>
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                          {categoryPermissions.map(permission => {
                            const isChecked = (editedPermissions[roleData.role] || new Set()).has(permission.id);
                            return (
                              <label
                                key={permission.id}
                                className={`flex items-start gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all ${
                                  isChecked
                                    ? 'border-red-500 bg-red-50'
                                    : 'border-slate-200 bg-white hover:border-slate-300'
                                }`}
                              >
                                <div className="mt-0.5">
                                  <input
                                    type="checkbox"
                                    checked={isChecked}
                                    onChange={() => togglePermission(roleData.role, permission.id)}
                                    className="w-5 h-5 text-red-600 rounded focus:ring-red-500 cursor-pointer"
                                  />
                                </div>
                                <div className="flex-1">
                                  <div className="font-semibold text-sm text-slate-800">{permission.name}</div>
                                  <div className="text-xs text-slate-500 mt-1">{permission.description}</div>
                                </div>
                                {isChecked ? (
                                  <Check className="w-5 h-5 text-red-600 flex-shrink-0" />
                                ) : (
                                  <X className="w-5 h-5 text-slate-300 flex-shrink-0" />
                                )}
                              </label>
                            );
                          })}
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Save Button */}
                <div className="mt-6 pt-6 border-t border-slate-200 flex justify-end">
                  <button
                    onClick={() => saveRolePermissions(roleData.role)}
                    disabled={saving}
                    className="flex items-center gap-2 px-6 py-3 bg-red-600 text-white rounded-xl hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-semibold"
                  >
                    <Save className="w-5 h-5" />
                    {saving ? 'Saving...' : 'Save Permissions'}
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Audit Log Modal */}
      <Modal isOpen={showAuditModal} onClose={() => setShowAuditModal(false)} title="Permission Audit Log">
        <div className="p-6 max-h-96 overflow-y-auto">
          {auditLogs.length === 0 ? (
            <div className="text-center py-8 text-slate-500">
              <History className="w-12 h-12 mx-auto mb-3 text-slate-300" />
              <p>No permission changes recorded yet</p>
            </div>
          ) : (
            <div className="space-y-4">
              {auditLogs.map(log => (
                <div key={log.id} className="p-4 bg-slate-50 rounded-xl border border-slate-200">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <span className={`px-2 py-1 rounded text-xs font-bold ${
                        log.action === 'update' ? 'bg-blue-100 text-blue-700' :
                        log.action === 'create' ? 'bg-green-100 text-green-700' :
                        'bg-red-100 text-red-700'
                      }`}>
                        {log.action.toUpperCase()}
                      </span>
                      <span className="font-semibold text-sm">{log.role}</span>
                    </div>
                    <span className="text-xs text-slate-500">
                      {new Date(log.timestamp).toLocaleString()}
                    </span>
                  </div>
                  <div className="text-sm text-slate-700 mb-2">
                    <span className="font-semibold">{log.changed_by_name}</span> ({log.changed_by_role})
                  </div>
                  {log.reason && (
                    <div className="text-xs text-slate-600 bg-white p-2 rounded border">
                      <span className="font-semibold">Reason:</span> {log.reason}
                    </div>
                  )}
                  <div className="mt-2 flex gap-4 text-xs">
                    <div>
                      <span className="text-slate-500">Old:</span> {log.old_permissions.length} permissions
                    </div>
                    <div>
                      <span className="text-slate-500">New:</span> {log.new_permissions.length} permissions
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
};

export default RolePermissions;
