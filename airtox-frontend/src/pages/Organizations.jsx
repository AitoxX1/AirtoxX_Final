import { useState, useEffect, useCallback, useRef } from 'react';
import { ShieldCheck, Plus, Edit3, Trash2, X, Building2, MapPin, Eye, Factory, Users, Upload, HelpCircle, Globe, Search, ChevronDown, Loader, Check } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getAllOrganizations, createOrganization, updateOrganization, deleteOrganization } from '../api/organizations';
import { createFacility, getFacilities, updateFacility, getIQAirStates, getIQAirCities } from '../api/facilities';
import { Badge } from '../components/ui/Badge';
import { Pagination } from '../components/ui/Pagination';
import { usePermissions } from '../hooks/usePermissions';

export default function OrganizationsPage({ showToast }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const [orgs, setOrgs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [pagination, setPagination] = useState({ page: 1, pageSize: 20, total: 0, totalPages: 0 });
  const [showOrgForm, setShowOrgForm] = useState(false);
  const [editingOrg, setEditingOrg] = useState(null);
  const [orgFormData, setOrgFormData] = useState({ name: '', code: '', email: '', phone: '', address: '', org_type: 'industrial' });
  const [showFacilityForm, setShowFacilityForm] = useState(false);
  const [selectedOrg, setSelectedOrg] = useState(null);
  const [facilityFormData, setFacilityFormData] = useState({ name: '', facility_type: 'industrial', zone_id: '', address: '', description: '' });
  const [showFacilitiesModal, setShowFacilitiesModal] = useState(false);
  const [orgFacilities, setOrgFacilities] = useState([]);
  const [loadingFacilities, setLoadingFacilities] = useState(false);
  const [showBulkAssignment, setShowBulkAssignment] = useState(false);
  const [allFacilities, setAllFacilities] = useState([]);
  const [selectedFacilities, setSelectedFacilities] = useState([]);
  const [bulkAssignData, setBulkAssignData] = useState({ targetOrgId: '', facilityIds: [] });
  const [activeTooltip, setActiveTooltip] = useState(null);
  
  // IQAir sensor locator — two-step: select state first, then city
  const [iqairStates, setIQAirStates] = useState([]);
  const [iqairCities, setIQAirCities] = useState([]);
  const [iqairSelected, setIQAirSelected] = useState(null); // { city, state }
  // State step
  const [iqairStateDropdownOpen, setIQAirStateDropdownOpen] = useState(false);
  const [iqairStateLoading, setIQAirStateLoading] = useState(false);
  // City step
  const [iqairCityDropdownOpen, setIQAirCityDropdownOpen] = useState(false);
  const [iqairCityLoading, setIQAirCityLoading] = useState(false);
  const [iqairCitySearch, setIQAirCitySearch] = useState('');
  const iqairStateRef = useRef(null);
  const iqairCityRef = useRef(null);

  const fetchOrgs = useCallback(async (page = pagination.page, pageSize = pagination.pageSize) => {
    if (!authToken) return;
    setLoading(true);
    try {
      const data = await getAllOrganizations(authToken, page, pageSize);
      setOrgs(data.data?.organizations || data.results || data);
      setPagination({
        page: data.page || page,
        pageSize: data.page_size || pageSize,
        total: data.total || 0,
        totalPages: Math.ceil((data.total || 0) / (data.page_size || pageSize))
      });
    } catch (err) {
      console.error('Error fetching organizations:', err);
    } finally {
      setLoading(false);
    }
  }, [authToken, pagination.page, pagination.pageSize]);

  const fetchAllFacilities = useCallback(async () => {
    if (!authToken) return;
    try {
      const data = await getFacilities(authToken);
      setAllFacilities(data.results || data);
    } catch (err) {
      console.error('Error fetching facilities:', err);
    }
  }, [authToken]);

  useEffect(() => { 
    fetchOrgs(); 
    fetchAllFacilities();
  }, [fetchOrgs, fetchAllFacilities]);

  // --- IQAir two-step selector: State → City ---

  // Fetch states when state dropdown opens
  const handleStateFocus = async () => {
    if (iqairStates.length > 0) {
      setIQAirStateDropdownOpen(true);
      return;
    }
    setIQAirStateLoading(true);
    setIQAirStateDropdownOpen(true);
    try {
      const result = await getIQAirStates(authToken, 'Pakistan');
      const states = result.data || [];
      setIQAirStates(states);
    } catch (err) {
      console.error('Failed to fetch IQAir states:', err);
      setIQAirStates([]);
    } finally {
      setIQAirStateLoading(false);
    }
  };

  // User selects a state → save it, then fetch cities for that state
  const handleStateSelect = async (stateName, countryName) => {
    // Save the selected state immediately so it persists even if IQAir API doesn't return state in city data
    setFacilityFormData(prev => ({
      ...prev,
      iqair_state: stateName,
      iqair_country: countryName || 'Pakistan'
    }));
    setIQAirCityLoading(true);
    setIQAirCitySearch('');
    try {
      const result = await getIQAirCities(authToken, countryName || 'Pakistan', stateName);
      const cities = result.data || [];
      setIQAirCities(cities);
      // Automatically open the city dropdown
      setIQAirCityDropdownOpen(true);
    } catch (err) {
      console.error('Failed to fetch IQAir cities:', err);
      setIQAirCities([]);
    } finally {
      setIQAirCityLoading(false);
      setIQAirStateDropdownOpen(false);
    }
  };

  // User selects a city → store it (state is already saved from handleStateSelect)
  const handleCitySelect = (cityName, stateName) => {
    // Use the passed stateName, or fall back to what was saved when the state was selected
    const finalState = stateName || facilityFormData.iqair_state || '';
    const finalCountry = facilityFormData.iqair_country || 'Pakistan';
    setIQAirSelected({ city: cityName, state: finalState });
    setFacilityFormData(prev => ({
      ...prev,
      iqair_city: cityName,
      iqair_state: finalState,
      iqair_country: finalCountry
    }));
    setIQAirCityDropdownOpen(false);
    setIQAirCitySearch('');
  };

  const handleIQAirRemove = () => {
    setIQAirSelected(null);
    setIQAirCities([]);
    setIQAirStates([]);
    setIQAirCitySearch('');
    setFacilityFormData(prev => ({
      ...prev,
      iqair_city: '',
      iqair_state: '',
      iqair_country: ''
    }));
  };

  // Close dropdowns when clicking outside
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (iqairStateRef.current && !iqairStateRef.current.contains(e.target)) {
        setIQAirStateDropdownOpen(false);
      }
      if (iqairCityRef.current && !iqairCityRef.current.contains(e.target)) {
        setIQAirCityDropdownOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSave = async () => {
    try {
      if (editingOrg) {
        await updateOrganization(authToken, editingOrg.id, orgFormData);
        showToast?.('Organization updated');
      } else {
        await createOrganization(authToken, orgFormData);
        showToast?.('Organization created');
      }
      setShowOrgForm(false);
      setEditingOrg(null);
      fetchOrgs();
    } catch (err) { showToast?.(err.message, 'error'); }
  };

  const handleDelete = async (orgId, orgName) => {
    if (!window.confirm(`Are you sure you want to delete organization "${orgName}"? This will also affect all associated facilities and users.`)) {
      return;
    }
    try {
      await deleteOrganization(authToken, orgId);
      showToast?.('Organization deleted successfully');
      fetchOrgs();
    } catch (err) { 
      showToast?.(err.message || 'Failed to delete organization', 'error'); 
    }
  };

  const handleCreateFacility = async () => {
    if (!selectedOrg || !facilityFormData.name) return;
    try {
      await createFacility(authToken, {
        ...facilityFormData,
        organization_id: selectedOrg.id,
        organization_name: selectedOrg.name
      });
      showToast?.('Facility created successfully');
      setShowFacilityForm(false);
      setSelectedOrg(null);
      setFacilityFormData({ name: '', facility_type: 'industrial', zone_id: '', address: '', description: '' });
      setIQAirSelected(null);
      setIQAirStates([]);
      setIQAirCities([]);
      setIQAirCitySearch('');
      // Refresh the facilities for the selected org
      if (selectedOrg.id === orgFacilities[0]?.organization_id) {
        handleViewFacilities(selectedOrg);
      }
    } catch (err) { showToast?.(err.message, 'error'); }
  };

  const handleViewFacilities = async (org) => {
    setSelectedOrg(org);
    setLoadingFacilities(true);
    setShowFacilitiesModal(true);
    try {
      const facilitiesData = await getFacilities(authToken);
      const orgSpecificFacilities = facilitiesData.results?.filter(f => f.organization_id === org.id) || 
                                  facilitiesData.filter(f => f.organization_id === org.id) || [];
      setOrgFacilities(orgSpecificFacilities);
    } catch (err) {
      showToast?.('Failed to load facilities', 'error');
      setOrgFacilities([]);
    } finally {
      setLoadingFacilities(false);
    }
  };

  const toggleFacilitySelection = (facilityId) => {
    setSelectedFacilities(prev => 
      prev.includes(facilityId) 
        ? prev.filter(id => id !== facilityId) 
        : [...prev, facilityId]
    );
  };

  const handleBulkAssign = async () => {
    if (!bulkAssignData.targetOrgId || selectedFacilities.length === 0) {
      showToast?.('Please select both organization and facilities', 'error');
      return;
    }

    try {
      // Update each selected facility with the target organization ID
      for (const facilityId of selectedFacilities) {
        await updateFacility(authToken, facilityId, { organization_id: bulkAssignData.targetOrgId });
      }

      showToast?.(`${selectedFacilities.length} facilities assigned successfully`);
      setShowBulkAssignment(false);
      setSelectedFacilities([]);
      setBulkAssignData({ targetOrgId: '', facilityIds: [] });
      
      // Refresh data
      fetchOrgs();
      fetchAllFacilities();
    } catch (err) {
      showToast?.(`Error assigning facilities: ${err.message}`, 'error');
    }
  };

  // Help tooltip content for each section
  const tooltipContent = {
    'organizations': 'Manage organizations that own and operate facilities. Organizations group related facilities under one entity.',
    'create-org': 'Create a new organization to manage multiple facilities. Requires unique code and contact information.',
    'edit-org': 'Update organization details, contact info, or type. Changes affect all associated facilities.',
    'view-facilities': 'See all facilities belonging to this organization. Manage facility assignments here.',
    'bulk-assign': 'Assign multiple unassigned facilities to an organization at once. Useful for initial setup.',
    'actions': {
      'view': 'View organization details and all associated facilities',
      'edit': 'Modify organization name, contact info, or type',
      'facilities': 'See and manage facilities owned by this organization',
      'delete': 'Remove organization (only if no facilities are assigned)'
    }
  };

  const toggleTooltip = (key) => {
    setActiveTooltip(activeTooltip === key ? null : key);
  };

  return (
    <div className="p-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="relative">
          <h1 className="text-2xl font-black text-slate-800 flex items-center gap-2">
            Organizations
            <button onClick={() => toggleTooltip('organizations')} className="text-slate-400 hover:text-blue-600 transition-colors" title="What is this?">
              <HelpCircle size={18} />
            </button>
          </h1>
          {activeTooltip === 'organizations' && (
            <div className="absolute top-10 left-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-72">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['organizations']}
            </div>
          )}
          <p className="text-slate-400 text-sm mt-0.5">Manage registered organizations</p>
        </div>
        <div className="flex gap-3">
          {(user?.role === 'super_admin' || user?.role === 'epa_authority') && (
            <button 
              onClick={() => setShowBulkAssignment(true)}
              className="bg-purple-600 text-white px-4 py-2.5 rounded-xl font-bold text-sm hover:bg-purple-700 transition-colors flex items-center gap-2"
            >
              <Users size={16} /> Bulk Assign Facilities
            </button>
          )}
          {hasPermission('canCreateUsers') && (
            <button onClick={() => { setEditingOrg(null); setOrgFormData({ name: '', code: '', email: '', phone: '', address: '', org_type: 'industrial' }); setShowOrgForm(true); }} className="bg-blue-600 text-white px-4 py-2.5 rounded-xl font-bold text-sm hover:bg-blue-700 transition-colors flex items-center gap-2">
              <Plus size={16} /> Create Organization
            </button>
          )}
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-6">
        {orgs.length === 0 ? (
          <div className="text-center py-12">
            <ShieldCheck size={48} className="text-slate-200 mx-auto mb-4" />
            <p className="text-slate-400 font-bold">No organizations yet</p>
            <p className="text-slate-300 text-sm mt-1">Click "Create New Organization" to get started</p>
          </div>
        ) : (
          <div className="space-y-4">
            {orgs.map((org) => (
              <div key={org.id} className="flex items-center justify-between p-4 border border-slate-100 rounded-xl hover:bg-slate-50 transition-colors">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
                    <ShieldCheck size={16} className="text-blue-600" />
                  </div>
                  <div>
                    <p className="font-bold text-slate-800">{org.name}</p>
                    <p className="text-xs text-slate-400">{org.code} · {org.org_type} · {org.email}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <p className="text-sm font-bold text-slate-700">{org.user_count || 0} Users</p>
                    <p className="text-xs text-slate-400">{org.is_active ? 'Active' : 'Inactive'}</p>
                  </div>
                  <Badge text={org.verified ? 'Verified' : 'Unverified'} className={org.verified ? 'bg-emerald-100 text-emerald-600' : 'bg-yellow-100 text-yellow-600'} />
                  {hasPermission('canEditData') && (
                    <>
                      <button onClick={() => handleViewFacilities(org)} className="p-2 text-purple-600 hover:bg-purple-50 rounded-lg" title="View Facilities"><Eye size={15} /></button>
                      <button onClick={() => { setSelectedOrg(org); setShowFacilityForm(true); }} className="p-2 text-green-600 hover:bg-green-50 rounded-lg" title="Add Facility"><Building2 size={15} /></button>
                      <button onClick={() => { setEditingOrg(org); setOrgFormData({ name: org.name, code: org.code, email: org.email, phone: org.phone || '', address: org.address || '', org_type: org.org_type || 'industrial' }); setShowOrgForm(true); }} className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg"><Edit3 size={15} /></button>
                      <button onClick={() => handleDelete(org.id, org.name)} className="p-2 text-red-500 hover:bg-red-50 rounded-lg" title="Delete Organization"><Trash2 size={15} /></button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
        {/* Pagination */}
        <Pagination 
          pagination={pagination} 
          onPageChange={(page) => fetchOrgs(page, pagination.pageSize)}
          onPageSizeChange={(pageSize) => fetchOrgs(1, pageSize)}
        />
      </div>

      {showOrgForm && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-lg font-black text-slate-800">{editingOrg ? 'Update Organization' : 'Create Organization'}</h3>
              <button onClick={() => { setShowOrgForm(false); setEditingOrg(null); }} className="text-slate-400 hover:text-slate-600"><X size={20} /></button>
            </div>
            <div className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Name</label>
                  <input value={orgFormData.name} onChange={e => setOrgFormData({ ...orgFormData, name: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Code</label>
                  <input value={orgFormData.code} onChange={e => setOrgFormData({ ...orgFormData, code: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Email</label>
                  <input value={orgFormData.email} onChange={e => setOrgFormData({ ...orgFormData, email: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Phone</label>
                  <input value={orgFormData.phone} onChange={e => setOrgFormData({ ...orgFormData, phone: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
                </div>
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Address</label>
                <textarea value={orgFormData.address} onChange={e => setOrgFormData({ ...orgFormData, address: e.target.value })} rows={3} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Organization Type</label>
                <select 
                  value={orgFormData.org_type} 
                  onChange={e => setOrgFormData({ ...orgFormData, org_type: e.target.value })} 
                  className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm bg-white"
                >
                  <option value="epa">Environmental Protection Agency</option>
                  <option value="industrial">Industrial Facility</option>
                  <option value="consulting">Consulting Firm</option>
                  <option value="government">Government Agency</option>
                </select>
              </div>
              <div className="flex gap-3 pt-4">
                <button onClick={() => { setShowOrgForm(false); setEditingOrg(null); }} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold">Cancel</button>
                <button onClick={handleSave} className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-xl font-bold hover:bg-blue-700">
                  {editingOrg ? 'Update' : 'Create'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {showFacilityForm && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-lg font-black text-slate-800">Create Facility for {selectedOrg?.name}</h3>
              <button onClick={() => { setShowFacilityForm(false); setSelectedOrg(null); setFacilityFormData({ name: '', facility_type: 'industrial', zone_id: '', address: '', description: '' }); setIQAirSelected(null); setIQAirStates([]); setIQAirCities([]); setIQAirCitySearch(''); }} className="text-slate-400 hover:text-slate-600"><X size={20} /></button>
            </div>
            <div className="p-6 space-y-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Facility Name</label>
                <input value={facilityFormData.name} onChange={e => setFacilityFormData({ ...facilityFormData, name: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" placeholder="Enter facility name" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Type</label>
                  <select value={facilityFormData.facility_type} onChange={e => setFacilityFormData({ ...facilityFormData, facility_type: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm">
                    <option value="industrial">Industrial</option>
                    <option value="commercial">Commercial</option>
                    <option value="residential">Residential</option>
                    <option value="institutional">Institutional</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Zone ID (Optional)</label>
                  <input value={facilityFormData.zone_id} onChange={e => setFacilityFormData({ ...facilityFormData, zone_id: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" placeholder="Zone ID" />
                </div>
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Address</label>
                <textarea value={facilityFormData.address} onChange={e => setFacilityFormData({ ...facilityFormData, address: e.target.value })} rows={3} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" placeholder="Enter facility address" />
              </div>
              
              {/* IQAir Sensor Locator — Two-step: State → City */}
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5 flex items-center gap-1.5">
                  <Globe size={14} className="text-blue-500" /> IQAir Sensor Locator
                </label>
                <p className="text-[10px] text-slate-400 mb-2">
                  Select a state, then choose a city to link IQAir reference AQI data to this facility.
                </p>

                {iqairSelected ? (
                  /* --- Selected chip (both state + city chosen) --- */
                  <div className="flex items-center justify-between px-3 py-2 border border-blue-300 bg-blue-50 rounded-xl">
                    <div className="flex items-center gap-2">
                      <MapPin size={14} className="text-blue-500" />
                      <span className="text-sm font-semibold text-blue-700">
                        {iqairSelected.city}, {iqairSelected.state}
                      </span>
                    </div>
                    <button onClick={handleIQAirRemove} className="text-blue-400 hover:text-red-500 transition-colors">
                      <X size={16} />
                    </button>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {/* --- Step 1: State selector --- */}
                    <div className="relative" ref={iqairStateRef}>
                      <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                        Step 1: Select State
                      </label>
                      <div
                        className="flex items-center gap-2 w-full px-3 py-2 border border-slate-200 rounded-xl text-sm cursor-pointer hover:border-blue-300 transition-colors"
                        onClick={handleStateFocus}
                      >
                        <MapPin size={14} className="text-slate-400" />
                        <span className="flex-1 text-slate-500">
                          {iqairStates.length > 0 ? 'Choose a state...' : 'Click to load states...'}
                        </span>
                        {iqairStateLoading ? (
                          <Loader size={14} className="animate-spin text-slate-400" />
                        ) : (
                          <ChevronDown size={14} className="text-slate-400" />
                        )}
                      </div>

                      {iqairStateDropdownOpen && (
                        <div className="absolute z-50 mt-1 w-full bg-white border border-slate-200 rounded-xl shadow-lg max-h-48 overflow-y-auto">
                          {iqairStateLoading ? (
                            <div className="p-4 text-center text-sm text-slate-400">
                              <Loader size={20} className="animate-spin mx-auto mb-2" />
                              Loading states...
                            </div>
                          ) : iqairStates.length === 0 ? (
                            <div className="p-4 text-center text-sm text-slate-400">
                              No states found. Check your IQAir API key in Settings.
                            </div>
                          ) : (
                            iqairStates.map((s, idx) => {
                              const stateName = s.state || s;
                              const countryName = s.country || 'Pakistan';
                              return (
                                <button
                                  key={idx}
                                  onClick={() => handleStateSelect(stateName, countryName)}
                                  className="w-full text-left px-3 py-2.5 text-sm hover:bg-blue-50 transition-colors flex items-center gap-2 border-b border-slate-50 last:border-0"
                                >
                                  <MapPin size={14} className="text-slate-400" />
                                  <span>{stateName}</span>
                                </button>
                              );
                            })
                          )}
                        </div>
                      )}
                    </div>

                    {/* --- Step 2: City selector (appears after state is chosen) --- */}
                    {iqairCities.length > 0 && (
                      <div className="relative" ref={iqairCityRef}>
                        <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                          Step 2: Select City
                        </label>
                        <div
                          className="flex items-center gap-2 w-full px-3 py-2 border border-slate-200 rounded-xl text-sm cursor-pointer hover:border-blue-300 transition-colors"
                          onClick={() => setIQAirCityDropdownOpen(!iqairCityDropdownOpen)}
                        >
                          <Search size={14} className="text-slate-400" />
                          <input
                            type="text"
                            placeholder="Search cities..."
                            value={iqairCitySearch}
                            onChange={e => {
                              setIQAirCitySearch(e.target.value);
                              setIQAirCityDropdownOpen(true);
                            }}
                            onFocus={() => setIQAirCityDropdownOpen(true)}
                            className="flex-1 outline-none bg-transparent text-sm"
                          />
                          {iqairCityLoading ? (
                            <Loader size={14} className="animate-spin text-slate-400" />
                          ) : (
                            <ChevronDown size={14} className="text-slate-400" />
                          )}
                        </div>

                        {iqairCityDropdownOpen && (
                          <div className="absolute z-50 mt-1 w-full bg-white border border-slate-200 rounded-xl shadow-lg max-h-48 overflow-y-auto">
                            {iqairCityLoading ? (
                              <div className="p-4 text-center text-sm text-slate-400">
                                <Loader size={20} className="animate-spin mx-auto mb-2" />
                                Loading cities...
                              </div>
                            ) : iqairCities.length === 0 ? (
                              <div className="p-4 text-center text-sm text-slate-400">
                                No cities found for this state.
                              </div>
                            ) : (
                              iqairCities
                                .filter(c => {
                                  const city = (c.city || c).toString().toLowerCase();
                                  const q = iqairCitySearch.toLowerCase();
                                  return !q || city.includes(q);
                                })
                                .map((c, idx) => {
                                  const cityName = c.city || c;
                                  const stateName = c.state || facilityFormData.iqair_state || '';
                                  return (
                                    <button
                                      key={idx}
                                      onClick={() => handleCitySelect(cityName, stateName)}
                                      className="w-full text-left px-3 py-2.5 text-sm hover:bg-blue-50 transition-colors flex items-center gap-2 border-b border-slate-50 last:border-0"
                                    >
                                      <MapPin size={14} className="text-slate-400" />
                                      <span>{cityName}</span>
                                    </button>
                                  );
                                })
                            )}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Description</label>
                <textarea value={facilityFormData.description} onChange={e => setFacilityFormData({ ...facilityFormData, description: e.target.value })} rows={2} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" placeholder="Enter facility description" />
              </div>
              <div className="flex gap-3 pt-4">
                <button onClick={() => { setShowFacilityForm(false); setSelectedOrg(null); setFacilityFormData({ name: '', facility_type: 'industrial', zone_id: '', address: '', description: '' }); setIQAirSelected(null); setIQAirStates([]); setIQAirCities([]); setIQAirCitySearch(''); }} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold">Cancel</button>
                <button onClick={handleCreateFacility} className="flex-1 px-4 py-2 bg-green-600 text-white rounded-xl font-bold hover:bg-green-700">
                  Create Facility
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {showFacilitiesModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-lg font-black text-slate-800">Facilities for {selectedOrg?.name}</h3>
              <button onClick={() => { setShowFacilitiesModal(false); setSelectedOrg(null); setOrgFacilities([]); }} className="text-slate-400 hover:text-slate-600"><X size={20} /></button>
            </div>
            <div className="p-6">
              {loadingFacilities ? (
                <div className="text-center py-12">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
                  <p className="text-slate-500">Loading facilities...</p>
                </div>
              ) : orgFacilities.length === 0 ? (
                <div className="text-center py-12">
                  <Factory size={48} className="text-slate-200 mx-auto mb-4" />
                  <p className="text-slate-400 font-bold">No facilities found</p>
                  <p className="text-slate-300 text-sm mt-1">Click "Add Facility" to create the first facility for this organization.</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {orgFacilities.map((facility) => (
                    <div key={facility.id} className="p-4 border border-slate-200 rounded-xl">
                      <div className="flex items-center gap-3 mb-3">
                        <div className="w-8 h-8 bg-green-100 rounded-full flex items-center justify-center">
                          <Factory size={16} className="text-green-600" />
                        </div>
                        <div className="flex-1">
                          <h4 className="font-bold text-slate-800">{facility.name}</h4>
                          <p className="text-xs text-slate-400 capitalize">{facility.facility_type?.replace('_', ' ')}</p>
                        </div>
                        <Badge text={facility.is_active ? 'Active' : 'Inactive'} className={facility.is_active ? 'bg-emerald-100 text-emerald-600' : 'bg-slate-100 text-slate-600'} />
                      </div>
                      <div className="space-y-2 text-sm">
                        <div className="flex items-center gap-2">
                          <MapPin size={12} className="text-slate-400" />
                          <span className="text-slate-600">{facility.address || 'No address provided'}</span>
                        </div>
                        {facility.zone_id && (
                          <div className="flex items-center gap-2">
                            <div className="w-3 h-3 bg-blue-100 rounded-full"></div>
                            <span className="text-slate-600">Zone: {facility.zone_id}</span>
                          </div>
                        )}
                        {facility.description && (
                          <p className="text-slate-500 text-xs mt-2">{facility.description}</p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {showBulkAssignment && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-lg font-black text-slate-800">Bulk Assign Facilities to Organization</h3>
              <button onClick={() => { setShowBulkAssignment(false); setSelectedFacilities([]); setBulkAssignData({ targetOrgId: '', facilityIds: [] }); }} className="text-slate-400 hover:text-slate-600"><X size={20} /></button>
            </div>
            <div className="p-6 space-y-6">
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-2">Select Target Organization</label>
                <select 
                  value={bulkAssignData.targetOrgId} 
                  onChange={e => setBulkAssignData({...bulkAssignData, targetOrgId: e.target.value})}
                  className="w-full border border-slate-200 rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">Choose an organization</option>
                  {orgs.map(org => (
                    <option key={org.id} value={org.id}>{org.name}</option>
                  ))}
                </select>
              </div>
              
              <div>
                <label className="block text-sm font-bold text-slate-700 mb-2">Select Facilities to Assign</label>
                <div className="max-h-96 overflow-y-auto border border-slate-200 rounded-xl p-4">
                  {allFacilities.length === 0 ? (
                    <div className="text-center py-8 text-slate-500">No facilities available</div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {allFacilities.map(facility => (
                        <div 
                          key={facility.id}
                          onClick={() => toggleFacilitySelection(facility.id)}
                          className={`p-3 border rounded-lg cursor-pointer transition-all ${
                            selectedFacilities.includes(facility.id) 
                              ? 'border-blue-500 bg-blue-50' 
                              : 'border-slate-200 hover:bg-slate-50'
                          }`}
                        >
                          <div className="flex items-center gap-3">
                            <div className={`w-5 h-5 rounded border flex items-center justify-center ${
                              selectedFacilities.includes(facility.id) 
                                ? 'bg-blue-500 border-blue-500' 
                                : 'border-slate-300'
                            }`}>
                              {selectedFacilities.includes(facility.id) && (
                                <svg className="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M5 13l4 4L19 7"></path>
                                </svg>
                              )}
                            </div>
                            <div className="flex-1">
                              <p className="font-medium text-slate-800">{facility.name}</p>
                              <p className="text-xs text-slate-500">{facility.organization_name || 'Unassigned'}</p>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
              
              <div className="flex justify-between pt-4">
                <p className="text-sm text-slate-600">
                  Selected: <span className="font-bold">{selectedFacilities.length}</span> facilities
                </p>
                <div className="flex gap-3">
                  <button 
                    onClick={() => { setShowBulkAssignment(false); setSelectedFacilities([]); setBulkAssignData({ targetOrgId: '', facilityIds: [] }); }}
                    className="px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button 
                    onClick={handleBulkAssign}
                    disabled={!bulkAssignData.targetOrgId || selectedFacilities.length === 0}
                    className="px-4 py-2 bg-purple-600 text-white rounded-xl font-bold hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Assign {selectedFacilities.length} Facilities
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}