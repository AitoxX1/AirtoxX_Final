import { useState, useEffect, useCallback } from 'react';
import { MapPin, Plus, Edit3, Trash2, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getZones, createZone, updateZone, deleteZone } from '../api/facilities';
import { getAllOrganizations } from '../api/organizations';
import { Badge } from '../components/ui/Badge';
import { usePermissions } from '../hooks/usePermissions';

export default function ZonesPage({ showToast }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const [zones, setZones] = useState([]);
  const [orgs, setOrgs] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [editingZone, setEditingZone] = useState(null);
  const [formData, setFormData] = useState({ name: '', code: '', description: '', organization_id: '' });

  const fetchData = useCallback(async () => {
    if (!authToken) return;
    console.log('User role:', user?.role); // Debug user role
    try {
      const [zoneRes, orgRes] = await Promise.all([getZones(authToken), getAllOrganizations(authToken)]);
      console.log('Zone response:', zoneRes); // Debug log
      const zonesData = zoneRes.data || zoneRes.zones || zoneRes.results || zoneRes;
      setZones(Array.isArray(zonesData) ? zonesData : []);
      const orgsData = orgRes.data?.organizations || orgRes.results || orgRes;
      setOrgs(Array.isArray(orgsData) ? orgsData : []);
    } catch (error) {
      console.error('Error fetching zones:', error);
      setZones([]);
    }
  }, [authToken, user]);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleSave = async () => {
    try {
      if (editingZone) {
        await updateZone(authToken, editingZone.id, formData);
        showToast?.('Zone updated');
      } else {
        await createZone(authToken, formData);
        showToast?.('Zone created');
      }
      setShowForm(false);
      setEditingZone(null);
      fetchData();
    } catch (err) { showToast?.(err.message, 'error'); }
  };

  const handleDelete = async (id, zoneName) => {
    if (!window.confirm(`Are you sure you want to delete zone "${zoneName}"?`)) {
      return;
    }
    try {
      await deleteZone(authToken, id);
      showToast?.('Zone deleted successfully');
      fetchData();
    } catch (err) { 
      showToast?.(err.message || 'Failed to delete zone', 'error'); 
    }
  };

  return (
    <div className="p-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-black text-slate-800">Zone Management</h1>
          <p className="text-slate-400 text-sm mt-0.5">Manage geographical zones for facility grouping</p>
        </div>
        {hasPermission('canEditData') && (
          <button onClick={() => { setEditingZone(null); setFormData({ name: '', code: '', description: '', organization_id: '' }); setShowForm(true); }} className="bg-blue-600 text-white px-4 py-2.5 rounded-xl font-bold text-sm hover:bg-blue-700 flex items-center gap-2">
            <Plus size={16} /> Create Zone
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {!Array.isArray(zones) || zones.length === 0 ? (
          <div className="col-span-full text-center py-12">
            <MapPin size={48} className="text-slate-200 mx-auto mb-4" />
            <p className="text-slate-400 font-bold">No zones configured</p>
          </div>
        ) : (
          zones.map((zone, i) => (
            <div key={i} className="bg-white p-5 rounded-2xl border border-slate-100 shadow-sm hover:shadow-md transition-all">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <div className="w-10 h-10 bg-emerald-100 rounded-xl flex items-center justify-center">
                    <MapPin size={18} className="text-emerald-600" />
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-800">{zone.name}</h3>
                    <p className="text-[10px] text-slate-400">{zone.code || 'No code'}</p>
                  </div>
                </div>
                <Badge text={zone.status || 'Active'} className={zone.status === 'Active' ? 'bg-emerald-100 text-emerald-600' : 'bg-yellow-100 text-yellow-600'} />
              </div>
              {zone.description && <p className="text-xs text-slate-500 mb-3">{zone.description}</p>}
              <div className="flex items-center justify-between pt-3 border-t border-slate-50">
                <p className="text-xs text-slate-400">{zone.facility_count || 0} facilities</p>
                <div className="flex gap-1">
                  {hasPermission('canEditData') && (
                    <>
                      <button onClick={() => { setEditingZone(zone); setFormData({ name: zone.name, code: zone.code || '', description: zone.description || '', organization_id: zone.organization_id || '' }); setShowForm(true); }} className="p-1.5 text-blue-600 hover:bg-blue-50 rounded-lg"><Edit3 size={14} /></button>
                      <button onClick={() => handleDelete(zone.id, zone.name)} className="p-1.5 text-red-500 hover:bg-red-50 rounded-lg" title="Delete Zone"><Trash2 size={14} /></button>
                    </>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {showForm && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-lg font-black text-slate-800">{editingZone ? 'Edit Zone' : 'Create Zone'}</h3>
              <button onClick={() => { setShowForm(false); setEditingZone(null); }} className="text-slate-400 hover:text-slate-600"><X size={20} /></button>
            </div>
            <div className="p-6 space-y-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Name</label>
                <input value={formData.name} onChange={e => setFormData({ ...formData, name: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Code</label>
                <input value={formData.code} onChange={e => setFormData({ ...formData, code: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Description</label>
                <textarea value={formData.description} onChange={e => setFormData({ ...formData, description: e.target.value })} rows={3} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Organization</label>
                <select value={formData.organization_id} onChange={e => setFormData({ ...formData, organization_id: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm">
                  <option value="">Select organization</option>
                  {orgs.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}
                </select>
              </div>
              <div className="flex gap-3 pt-4">
                <button onClick={() => { setShowForm(false); setEditingZone(null); }} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold">Cancel</button>
                <button onClick={handleSave} className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-xl font-bold hover:bg-blue-700">{editingZone ? 'Update' : 'Create'}</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}