import { useState, useEffect, useCallback } from 'react';
import { Cpu, MapPin, Activity, Wifi, Zap, BatteryWarning, AlertTriangle, CheckCircle, Edit3, Trash2, RefreshCw, Settings, Plus, Download, Upload, Clock, HelpCircle, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getFacilities } from '../api/facilities';
import { getSensorDevices, registerSensorDevice, assignDeviceToFacility, getOnlineUnassignedDevices, deleteSensorDevice, updateSensorDevice } from '../api/telemetry';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { Pagination } from '../components/ui/Pagination';
import { usePermissions } from '../hooks/usePermissions';

export default function SensorsPage({ showToast }) {
  const { authToken, user } = useAuth();
  const { hasPermission } = usePermissions(user?.role);
  const [facilities, setFacilities] = useState([]);
  const [devices, setDevices] = useState([]); // Changed from sensors to devices
  const [selectedDevice, setSelectedDevice] = useState(null); // Changed from sensor to device
  const [showDeviceModal, setShowDeviceModal] = useState(false); // Changed from sensor to device
  const [sensorHealth, setSensorHealth] = useState({});
  const [loading, setLoading] = useState(false);
  const [pagination, setPagination] = useState({ page: 1, pageSize: 20, total: 0, totalPages: 0 });
  const [activeTooltip, setActiveTooltip] = useState(null);
  const [showRegisterModal, setShowRegisterModal] = useState(false);
  const [showRegistrationTypeModal, setShowRegistrationTypeModal] = useState(false);
  const [showAutoDetectModal, setShowAutoDetectModal] = useState(false);
  const [registerFormData, setRegisterFormData] = useState({
    device_id: '',
    device_name: '',
    facility_id: '',
    device_type: 'esp32'
  });
  const [isRegistering, setIsRegistering] = useState(false);
  
  // Assignment modal state
  const [showAssignModal, setShowAssignModal] = useState(false);
  const [assignFormData, setAssignFormData] = useState({
    device_id: '',
    facility_id: '',
    device_name: ''
  });
  const [isAssigning, setIsAssigning] = useState(false);
  
  // Auto-detection state
  const [detectedDevices, setDetectedDevices] = useState([]);
  const [isDetecting, setIsDetecting] = useState(false);
  const [selectedDetectedDevice, setSelectedDetectedDevice] = useState(null);
  
  // Edit device state
  const [showEditModal, setShowEditModal] = useState(false);
  const [editFormData, setEditFormData] = useState({
    device_id: '',
    device_name: '',
    device_type: 'esp32',
    facility_id: ''
  });
  const [isUpdating, setIsUpdating] = useState(false);

  // Delete confirmation state
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deviceToDelete, setDeviceToDelete] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const canRegisterNode = hasPermission('canViewAllFacilities');

  const fetchData = useCallback(async (page = pagination.page, pageSize = pagination.pageSize) => {
    if (!authToken) return;
    setLoading(true);
    try {
      const [facilitiesRes, devicesRes] = await Promise.all([
        getFacilities(authToken),
        getSensorDevices(authToken, { page, pageSize }) // Updated API call with pagination
      ]);
      
      const facilitiesData = facilitiesRes?.results || facilitiesRes;
      setFacilities(Array.isArray(facilitiesData) ? facilitiesData : []);
      
      // Process device data similar to how sensors were processed
      const devicesData = devicesRes?.results || devicesRes?.data || [];
      setDevices(devicesData);
      
      // Update pagination
      setPagination({
        page: devicesRes.page || page,
        pageSize: devicesRes.page_size || pageSize,
        total: devicesRes.total || devicesData.length || 0,
        totalPages: Math.ceil((devicesRes.total || devicesData.length || 0) / (devicesRes.page_size || pageSize))
      });

      // Calculate sensor health metrics
      const health = {};
      facilitiesData.forEach(facility => {
        if (facility.sensors && Array.isArray(facility.sensors)) {
          facility.sensors.forEach(sensor => {
            const batteryHealth = sensor.battery > 20 ? 'good' : sensor.battery > 10 ? 'warning' : 'critical';
            const signalHealth = sensor.signal_strength > -70 ? 'good' : sensor.signal_strength > -85 ? 'warning' : 'poor';
            const statusHealth = sensor.status === 'online' ? 'good' : 'critical';
            
            health[sensor.node_id || sensor.device_id] = {
              battery: batteryHealth,
              signal: signalHealth,
              status: statusHealth,
              overall: batteryHealth === 'good' && signalHealth === 'good' && statusHealth === 'good' ? 'good' : 
                      batteryHealth === 'critical' || signalHealth === 'poor' || statusHealth === 'critical' ? 'critical' : 'warning'
            };
          });
        }
      });
      setSensorHealth(health);
    } catch (error) {
      console.error('Failed to fetch facilities or devices:', error);
      showToast?.('Failed to load sensor data', 'error');
      setFacilities([]);
      setDevices([]);
    } finally {
      setLoading(false);
    }
  }, [authToken, pagination.page, pagination.pageSize]);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleViewDevice = (device) => { // Changed from sensor to device
    setSelectedDevice(device);
    setShowDeviceModal(true); // Changed from sensor to device
  };

  const handleExportDeviceData = (device) => { // Changed from sensor to device
    // Simulate CSV export
    const csvData = `Device ID,Name,Type,Facility,Status,Last Seen\n${device.device_id},${device.device_name},${device.device_type},${device.facility_name || device.facility_id},${device.is_online ? 'Online' : 'Offline'},${device.last_seen ? new Date(device.last_seen).toISOString() : 'Never'}`;
    const blob = new Blob([csvData], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `device_${device.device_id}_${new Date().toISOString().split('T')[0]}.csv`;
    link.click();
    window.URL.revokeObjectURL(url);
    showToast?.('Device data exported successfully', 'success');
  };

  const getHealthColor = (healthStatus) => {
    switch(healthStatus) {
      case 'good': return 'bg-emerald-100 text-emerald-600';
      case 'warning': return 'bg-amber-100 text-amber-600';
      case 'critical': return 'bg-red-100 text-red-600';
      default: return 'bg-slate-100 text-slate-600';
    }
  };

  // Help tooltip content for each section
  const tooltipContent = {
    'sensor-network': 'All ESP32 sensor devices connected to facilities. Register new devices via Manual or Automatic detection, then assign to facilities.',
    'online-status': 'Devices currently transmitting data to the platform.',
    'offline-status': 'Devices not communicating. May indicate power loss or connectivity issues.',
    'calibration': 'Sensor accuracy verification status. Regular calibration ensures reliable readings.',
    'registration': {
      'manual': 'Manually create device record with custom ID, name, and facility. Generates secret for ESP32 code.',
      'automatic': 'Scan for online devices that auto-registered. Select from detected list and assign to facility.',
      'assign': 'Link unassigned device to a facility. Device must be online and have valid credentials.'
    }
  };

  const toggleTooltip = (key) => {
    setActiveTooltip(activeTooltip === key ? null : key);
  };

  // Handle device registration
  const handleRegisterDevice = async () => {
    if (!registerFormData.device_id || !registerFormData.device_name || !registerFormData.facility_id) {
      showToast?.('Please fill in all required fields', 'error');
      return;
    }

    setIsRegistering(true);
    try {
      const result = await registerSensorDevice(authToken, registerFormData);
      showToast?.(`Device registered successfully! Device Secret: ${result.device_secret}`, 'success');
      
      // Show the device secret in an alert for user to copy
      alert(
        `Device Registered Successfully!\n\n` +
        `Device ID: ${result.device_id}\n` +
        `Device Secret: ${result.device_secret}\n\n` +
        `IMPORTANT: Copy this secret and add it to your ESP32 code:\n` +
        `const String deviceSecret = "${result.device_secret}";\n\n` +
        `This secret will not be shown again!`
      );
      
      setShowRegisterModal(false);
      setRegisterFormData({
        device_id: '',
        device_name: '',
        facility_id: '',
        device_type: 'esp32'
      });
      
      // Refresh device list
      fetchData();
    } catch (err) {
      showToast?.(err.message || 'Failed to register device', 'error');
    } finally {
      setIsRegistering(false);
    }
  };

  // Handle device assignment to facility
  const handleAssignDevice = async () => {
    if (!assignFormData.facility_id) {
      showToast?.('Please select a facility', 'error');
      return;
    }

    setIsAssigning(true);
    try {
      await assignDeviceToFacility(authToken, assignFormData.device_id, {
        facility_id: assignFormData.facility_id,
        device_name: assignFormData.device_name
      });
      
      showToast?.('Device assigned to facility successfully!', 'success');
      setShowAssignModal(false);
      setAssignFormData({
        device_id: '',
        facility_id: '',
        device_name: ''
      });
      
      fetchData();
    } catch (err) {
      showToast?.(err.message || 'Failed to assign device', 'error');
    } finally {
      setIsAssigning(false);
    }
  };

  // Handle automatic device detection
  const handleAutoDetectDevices = async () => {
    setShowAutoDetectModal(true);
    setIsDetecting(true);
    
    try {
      // Fetch online unassigned devices using dedicated endpoint
      const response = await getOnlineUnassignedDevices(authToken);
      const onlineUnassigned = response.data || [];
      
      setDetectedDevices(onlineUnassigned);
      
      if (onlineUnassigned.length === 0) {
        showToast?.('No online unassigned devices detected', 'info');
      } else {
        showToast?.(`Found ${onlineUnassigned.length} online device(s)`, 'success');
      }
    } catch (err) {
      showToast?.(err.message || 'Failed to detect devices', 'error');
      setDetectedDevices([]);
    } finally {
      setIsDetecting(false);
    }
  };

  // Handle selecting a detected device for assignment
  const handleSelectDetectedDevice = (device) => {
    setSelectedDetectedDevice(device);
    setAssignFormData({
      device_id: device.device_id,
      facility_id: '',
      device_name: device.device_name || `Device ${device.device_id}`
    });
    setShowAutoDetectModal(false);
    setShowAssignModal(true);
  };

  // Handle edit device — open modal with pre-filled data
  const handleEditDevice = (device) => {
    setEditFormData({
      device_id: device.device_id,
      device_name: device.device_name || '',
      device_type: device.device_type || 'esp32',
      facility_id: device.facility_id || ''
    });
    setShowEditModal(true);
  };

  // Handle update device submission
  const handleUpdateDevice = async () => {
    if (!editFormData.device_name) {
      showToast?.('Device name is required', 'error');
      return;
    }

    setIsUpdating(true);
    try {
      await updateSensorDevice(authToken, editFormData.device_id, {
        device_name: editFormData.device_name,
        device_type: editFormData.device_type,
        facility_id: editFormData.facility_id || undefined
      });
      showToast?.('Device updated successfully!', 'success');
      setShowEditModal(false);
      fetchData();
    } catch (err) {
      showToast?.(err.message || 'Failed to update device', 'error');
    } finally {
      setIsUpdating(false);
    }
  };

  // Handle delete device
  const handleDeleteDevice = (device) => {
    setDeviceToDelete(device);
    setShowDeleteModal(true);
  };

  // Confirm delete device
  const confirmDeleteDevice = async () => {
    if (!deviceToDelete) return;
    
    setIsDeleting(true);
    try {
      await deleteSensorDevice(authToken, deviceToDelete.device_id);
      showToast?.(`Device ${deviceToDelete.device_id} deleted successfully`, 'success');
      setShowDeleteModal(false);
      setDeviceToDelete(null);
      fetchData();
    } catch (err) {
      showToast?.(err.message || 'Failed to delete device', 'error');
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="space-y-4 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="relative">
          <h1 className="text-xl sm:text-2xl font-black text-slate-800 flex items-center gap-2">
            Sensor Device Network
            <button onClick={() => toggleTooltip('sensor-network')} className="text-slate-400 hover:text-emerald-600 transition-colors" title="What is this?">
              <HelpCircle size={18} />
            </button>
          </h1>
          {activeTooltip === 'sensor-network' && (
            <div className="absolute top-10 left-0 bg-slate-800 text-white text-xs p-3 rounded-lg shadow-lg max-w-xs z-50 w-72">
              <button onClick={() => setActiveTooltip(null)} className="absolute top-1 right-1 text-slate-400 hover:text-white">
                <X size={14} />
              </button>
              {tooltipContent['sensor-network']}
            </div>
          )}
          <p className="text-slate-400 text-sm mt-0.5">ESP32 device status, calibration, and uptime</p>
        </div>
        {/* Only Super Admin and EPA Authority can register devices */}
        {(user?.role === 'super_admin' || user?.role === 'epa_authority') && (
          <button
            onClick={() => {
              console.log('Register Device button clicked!');
              setShowRegistrationTypeModal(true);
            }}
            className="bg-emerald-600 text-white px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 hover:bg-emerald-700 transition-colors"
          >
            <Plus size={16} /> Register Device
          </button>
        )}
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center gap-3 mb-3">
            <div className="bg-blue-50 p-3 rounded-xl"><Cpu size={22} className="text-blue-600" /></div>
          </div>
          <p className="text-sm text-slate-400 font-medium">Total Devices</p>
          <h3 className="text-2xl font-black text-slate-800">{devices.length}</h3>
        </div>
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center gap-3 mb-3">
            <div className="bg-emerald-50 p-3 rounded-xl"><Wifi size={22} className="text-emerald-600" /></div>
          </div>
          <p className="text-sm text-slate-400 font-medium">Online</p>
          <h3 className="text-2xl font-black text-slate-800">{devices.filter(d => d.is_online).length}</h3>
        </div>
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center gap-3 mb-3">
            <div className="bg-red-50 p-3 rounded-xl"><BatteryWarning size={22} className="text-red-600" /></div>
          </div>
          <p className="text-sm text-slate-400 font-medium">Offline</p>
          <h3 className="text-2xl font-black text-slate-800">{devices.filter(d => !d.is_online).length}</h3>
        </div>
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center gap-3 mb-3">
            <div className="bg-amber-50 p-3 rounded-xl"><AlertTriangle size={22} className="text-amber-600" /></div>
          </div>
          <p className="text-sm text-slate-400 font-medium">Needs Attention</p>
          <h3 className="text-2xl font-black text-slate-800">{devices.filter(d => !d.is_online).length}</h3>
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
        {/* Desktop Table View - Hidden on mobile */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full min-w-[900px]">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-100">
                {['Device ID', 'Name', 'Type', 'Facility', 'Status', 'Battery', 'Last Seen', 'Actions'].map(h => (
                  <th key={h} className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {devices.length === 0 ? (
                <tr><td colSpan={8} className="px-5 py-12 text-center text-slate-400">
                  <Cpu size={32} className="mx-auto mb-3 text-slate-300" />
                  <p className="font-bold">No devices registered</p>
                  <p className="text-xs mt-1">Devices will appear here once registered</p>
                </td></tr>
              ) : (
                devices.map((d, i) => (
                  <tr key={i} className="hover:bg-slate-50/50 transition-colors">
                    <td className="px-5 py-4 font-mono font-bold text-slate-700 text-sm">{d.device_id}</td>
                    <td className="px-5 py-4">
                      <p className="font-bold text-slate-700 text-sm">{d.device_name}</p>
                      <p className="text-[10px] text-slate-400 capitalize">{d.device_type}</p>
                    </td>
                    <td className="px-5 py-4 text-sm text-slate-600 capitalize">{d.device_type}</td>
                    <td className="px-5 py-4">
                      {!d.facility_id ? (
                        <>
                          <p className="font-bold text-amber-600">Unassigned</p>
                          <p className="text-[10px] text-amber-400">Click Assign to link to facility</p>
                        </>
                      ) : (
                        <>
                          <p className="font-bold text-slate-700">{d.facility_name || d.facility_id}</p>
                          <p className="text-[10px] text-slate-400">{d.facility_name ? 'Assigned' : 'Facility ID'}</p>
                        </>
                      )}
                    </td>
                    <td className="px-5 py-4">
                      <Badge 
                        text={d.is_online ? 'online' : 'offline'} 
                        className={d.is_online ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600'} 
                      />
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-2">
                        <Zap size={14} className={d.battery_level > 50 ? 'text-emerald-500' : d.battery_level > 20 ? 'text-amber-500' : 'text-red-500'} />
                        <span className="text-sm font-bold text-slate-700">{d.battery_level || 'N/A'}%</span>
                      </div>
                    </td>
                    <td className="px-5 py-4 text-xs text-slate-500">{d.last_seen ? new Date(d.last_seen).toLocaleString() : 'Never'}</td>
                    <td className="px-5 py-4">
                      <div className="flex gap-2">
                        {/* Show Assign button for unassigned devices */}
                        {!d.facility_id && hasPermission('canEditData') && (
                          <button 
                            onClick={() => {
                              setAssignFormData({
                                device_id: d.device_id,
                                facility_id: '',
                                device_name: d.device_name
                              });
                              setShowAssignModal(true);
                            }} 
                            className="bg-amber-50 hover:bg-amber-100 text-amber-600 p-2 rounded-lg transition-colors" 
                            title="Assign to Facility"
                          >
                            <MapPin size={15} />
                          </button>
                        )}
                        <button onClick={() => handleViewDevice(d)} className="bg-slate-100 hover:bg-slate-200 text-slate-600 p-2 rounded-lg transition-colors" title="View Details"><Activity size={15} /></button>
                        <button onClick={() => handleExportDeviceData(d)} className="bg-emerald-50 hover:bg-emerald-100 text-emerald-600 p-2 rounded-lg transition-colors" title="Export Data"><Download size={15} /></button>
                        {hasPermission('canEditData') && (
                          <>
                            <button onClick={() => handleEditDevice(d)} className="bg-blue-50 hover:bg-blue-100 text-blue-600 p-2 rounded-lg transition-colors" title="Edit Device"><Edit3 size={15} /></button>
                            <button onClick={() => handleDeleteDevice(d)} className="bg-red-50 hover:bg-red-100 text-red-500 p-2 rounded-lg transition-colors" title="Delete Device"><Trash2 size={15} /></button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Mobile Card View - Hidden on desktop */}
        <div className="md:hidden divide-y divide-slate-100">
          {devices.length === 0 ? (
            <div className="px-5 py-12 text-center text-slate-400">
              <Cpu size={32} className="mx-auto mb-3 text-slate-300" />
              <p className="font-bold">No devices registered</p>
              <p className="text-xs mt-1">Devices will appear here once registered</p>
            </div>
          ) : (
            devices.map((d, i) => (
              <div key={i} className="p-4 space-y-3">
                {/* Header with Device ID & Status */}
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <p className="font-mono font-bold text-slate-700 text-sm truncate">
                      {d.device_id}
                    </p>
                    <p className="font-bold text-slate-700 text-sm mt-1">{d.device_name}</p>
                    <p className="text-[10px] text-slate-400 capitalize">{d.device_type}</p>
                  </div>
                  <Badge 
                    text={d.is_online ? 'online' : 'offline'} 
                    className={d.is_online ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600'} 
                  />
                </div>

                {/* Details Grid */}
                <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100">
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Facility</p>
                    {!d.facility_id ? (
                      <p className="text-sm font-bold text-amber-600 mt-0.5">Unassigned</p>
                    ) : (
                      <p className="text-sm font-bold text-slate-700 mt-0.5">{d.facility_name || d.facility_id}</p>
                    )}
                  </div>
                  <div>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Battery</p>
                    <div className="flex items-center gap-2 mt-0.5">
                      <Zap size={14} className={d.battery_level > 50 ? 'text-emerald-500' : d.battery_level > 20 ? 'text-amber-500' : 'text-red-500'} />
                      <span className="text-sm font-bold text-slate-700">{d.battery_level || 'N/A'}%</span>
                    </div>
                  </div>
                </div>

                {/* Last Seen */}
                <div className="pt-2 border-t border-slate-100">
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider mb-1">Last Seen</p>
                  <p className="text-xs text-slate-500">{d.last_seen ? new Date(d.last_seen).toLocaleString() : 'Never'}</p>
                </div>

                {/* Actions */}
                <div className="flex gap-2 pt-2">
                  {/* Show Assign button for unassigned devices */}
                  {!d.facility_id && hasPermission('canEditData') && (
                    <button 
                      onClick={() => {
                        setAssignFormData({
                          device_id: d.device_id,
                          facility_id: '',
                          device_name: d.device_name
                        });
                        setShowAssignModal(true);
                      }} 
                      className="flex-1 bg-amber-50 hover:bg-amber-100 text-amber-600 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5" 
                      title="Assign to Facility"
                    >
                      <MapPin size={15} /> Assign
                    </button>
                  )}
                  <button onClick={() => handleViewDevice(d)} className="flex-1 bg-slate-100 hover:bg-slate-200 text-slate-600 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5" title="View Details">
                    <Activity size={15} /> View
                  </button>
                  <button onClick={() => handleExportDeviceData(d)} className="flex-1 bg-emerald-50 hover:bg-emerald-100 text-emerald-600 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5" title="Export Data">
                    <Download size={15} /> Export
                  </button>
                  {hasPermission('canEditData') && (
                    <>
                      <button onClick={() => handleEditDevice(d)} className="flex-1 bg-blue-50 hover:bg-blue-100 text-blue-600 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5" title="Edit Device">
                        <Edit3 size={15} /> Edit
                      </button>
                      <button onClick={() => handleDeleteDevice(d)} className="flex-1 bg-red-50 hover:bg-red-100 text-red-500 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1.5" title="Delete Device">
                        <Trash2 size={15} /> Delete
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))
          )}
        </div>

        {/* Pagination */}
        <Pagination 
          pagination={pagination} 
          onPageChange={(page) => fetchData(page, pagination.pageSize)}
          onPageSizeChange={(pageSize) => fetchData(1, pageSize)}
        />
      </div>

      {showDeviceModal && selectedDevice && ( // Changed from sensor to device
        <Modal 
          isOpen={showDeviceModal} // Changed from sensor to device
          onClose={() => { 
            setShowDeviceModal(false); // Changed from sensor to device
            setSelectedDevice(null); // Changed from sensor to device
          }} 
          title={`Device Details - ${selectedDevice.device_id}`}
        >
          <div className="p-6 space-y-5">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">Status</p>
                <Badge 
                  text={selectedDevice.is_online ? 'online' : 'offline'} 
                  className={selectedDevice.is_online ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600'} 
                />
              </div>
              <div>
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">Facility</p>
                <p className="text-sm font-bold text-slate-800">{selectedDevice.facility_name || selectedDevice.facility_id}</p>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-4">
              <div className="text-center p-4 bg-slate-50 rounded-xl">
                <div className="flex items-center justify-center gap-2 mb-2">
                  <Cpu size={16} className="text-blue-600" />
                  <span className="text-sm font-bold text-slate-800 capitalize">{selectedDevice.device_type}</span>
                </div>
                <p className="text-xs text-slate-400">Device Type</p>
              </div>
              <div className="text-center p-4 bg-slate-50 rounded-xl">
                <div className="flex items-center justify-center gap-2 mb-2">
                  <Wifi size={16} className="text-blue-600" />
                  <span className="text-sm font-bold text-slate-800">{selectedDevice.is_online ? 'Online' : 'Offline'}</span>
                </div>
                <p className="text-xs text-slate-400">Connectivity</p>
              </div>
              <div className="text-center p-4 bg-slate-50 rounded-xl">
                <div className="flex items-center justify-center gap-2 mb-2">
                  <Clock size={16} className="text-purple-600" />
                  <span className="text-sm font-bold text-slate-800">
                    {selectedDevice.last_seen ? new Date(selectedDevice.last_seen).toLocaleDateString() : 'Never'}
                  </span>
                </div>
                <p className="text-xs text-slate-400">Last Seen</p>
              </div>
            </div>

            <div className="space-y-3">
              <div>
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">Device ID</p>
                <p className="text-sm font-bold text-slate-800 font-mono">{selectedDevice.device_id}</p>
              </div>
              <div>
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">Device Name</p>
                <p className="text-sm font-bold text-slate-800">{selectedDevice.device_name}</p>
              </div>
              <div>
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">Registration Date</p>
                <p className="text-sm text-slate-800">{selectedDevice.registration_date ? new Date(selectedDevice.registration_date).toLocaleString() : 'N/A'}</p>
              </div>
            </div>

            <div className="flex gap-3 pt-4">
              <button onClick={() => handleExportDeviceData(selectedDevice)} className="flex-1 px-4 py-2 bg-emerald-600 text-white rounded-xl font-bold hover:bg-emerald-700 transition-colors">
                Export Data
              </button>
              <button onClick={() => { setShowDeviceModal(false); setSelectedDevice(null); }} className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold">
                Close
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Registration Type Selection Modal */}
      {showRegistrationTypeModal && (
        <Modal 
          isOpen={showRegistrationTypeModal}
          onClose={() => setShowRegistrationTypeModal(false)} 
          title="Register New Device"
          maxWidth="max-w-xl"
        >
          <div className="space-y-4">
            <div className="bg-blue-50 border border-blue-200 p-4 rounded-xl">
              <p className="text-sm text-blue-800 font-bold mb-2">ℹ️ Choose Registration Method</p>
              <p className="text-xs text-blue-700">
                Select how you want to register a new sensor device.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-4">
              {/* Manual Registration Option */}
              <button
                onClick={() => {
                  setShowRegistrationTypeModal(false);
                  setShowRegisterModal(true);
                }}
                className="p-6 border-2 border-slate-200 rounded-2xl hover:border-emerald-500 hover:bg-emerald-50 transition-all text-left group"
              >
                <div className="flex items-start gap-4">
                  <div className="w-12 h-12 bg-emerald-100 rounded-xl flex items-center justify-center group-hover:bg-emerald-200 transition-colors">
                    <Edit3 size={24} className="text-emerald-600" />
                  </div>
                  <div className="flex-1">
                    <h3 className="font-bold text-slate-800 text-lg mb-1">Manual Registration</h3>
                    <p className="text-sm text-slate-600 mb-2">
                      Manually enter device details and assign to a facility
                    </p>
                    <ul className="text-xs text-slate-500 space-y-1">
                      <li className="flex items-center gap-2">
                        <CheckCircle size={14} className="text-emerald-500" />
                        Enter device ID, name, and type
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle size={14} className="text-emerald-500" />
                        Select facility during registration
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle size={14} className="text-emerald-500" />
                        Get device secret for ESP32 configuration
                      </li>
                    </ul>
                  </div>
                </div>
              </button>

              {/* Automatic Detection Option */}
              <button
                onClick={() => {
                  setShowRegistrationTypeModal(false);
                  handleAutoDetectDevices();
                }}
                className="p-6 border-2 border-slate-200 rounded-2xl hover:border-blue-500 hover:bg-blue-50 transition-all text-left group"
              >
                <div className="flex items-start gap-4">
                  <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center group-hover:bg-blue-200 transition-colors">
                    <Wifi size={24} className="text-blue-600" />
                  </div>
                  <div className="flex-1">
                    <h3 className="font-bold text-slate-800 text-lg mb-1">Automatic Detection</h3>
                    <p className="text-sm text-slate-600 mb-2">
                      Find online devices that are not yet assigned to a facility
                    </p>
                    <ul className="text-xs text-slate-500 space-y-1">
                      <li className="flex items-center gap-2">
                        <CheckCircle size={14} className="text-blue-500" />
                        Scan for online unassigned devices
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle size={14} className="text-blue-500" />
                        Select device from detected list
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle size={14} className="text-blue-500" />
                        Assign to facility after selection
                      </li>
                    </ul>
                  </div>
                </div>
              </button>
            </div>

            <div className="flex gap-3 pt-4">
              <button
                onClick={() => setShowRegistrationTypeModal(false)}
                className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Manual Registration Modal */}
      <Modal 
        isOpen={showRegisterModal}
        onClose={() => {
          console.log('Modal close clicked');
          setShowRegisterModal(false);
        }} 
        title="Register New Sensor Device"
        maxWidth="max-w-2xl"
      >
          <div className="space-y-4">
            <div className="bg-blue-50 border border-blue-200 p-4 rounded-xl">
              <p className="text-sm text-blue-800 font-bold mb-2">ℹ️ Important Information</p>
              <ul className="text-xs text-blue-700 space-y-1 list-disc list-inside">
                <li>Device ID must match what's in your ESP32 code</li>
                <li>A unique secret will be generated for authentication</li>
                <li>Copy the secret immediately - it won't be shown again!</li>
                <li>Select the facility where this device will be installed</li>
              </ul>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Device ID <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                value={registerFormData.device_id}
                onChange={(e) => setRegisterFormData({ ...registerFormData, device_id: e.target.value })}
                placeholder="e.g., esp32_001"
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
              />
              <p className="text-xs text-slate-400 mt-1">Must match the deviceId in your ESP32 code</p>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Device Name <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                value={registerFormData.device_name}
                onChange={(e) => setRegisterFormData({ ...registerFormData, device_name: e.target.value })}
                placeholder="e.g., Factory A - Main Sensor"
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Facility <span className="text-red-500">*</span>
              </label>
              <select
                value={registerFormData.facility_id}
                onChange={(e) => setRegisterFormData({ ...registerFormData, facility_id: e.target.value })}
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
              >
                <option value="">Select a facility...</option>
                {facilities.map((facility) => (
                  <option key={facility.id} value={facility.id}>
                    {facility.name} ({facility.facility_type})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Device Type
              </label>
              <select
                value={registerFormData.device_type}
                onChange={(e) => setRegisterFormData({ ...registerFormData, device_type: e.target.value })}
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
              >
                <option value="esp32">ESP32</option>
                <option value="arduino">Arduino</option>
                <option value="raspberry_pi">Raspberry Pi</option>
                <option value="other">Other</option>
              </select>
            </div>

            <div className="flex gap-3 pt-4">
              <button
                onClick={handleRegisterDevice}
                disabled={isRegistering}
                className={`flex-1 px-4 py-2 bg-emerald-600 text-white rounded-xl font-bold hover:bg-emerald-700 transition-colors ${isRegistering ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                {isRegistering ? 'Registering...' : 'Register Device'}
              </button>
              <button
                onClick={() => setShowRegisterModal(false)}
                disabled={isRegistering}
                className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        </Modal>

      {/* Auto-Detection Modal */}
      {showAutoDetectModal && (
        <Modal 
          isOpen={showAutoDetectModal}
          onClose={() => setShowAutoDetectModal(false)} 
          title="Detect Online Devices"
          maxWidth="max-w-2xl"
        >
          <div className="space-y-4">
            <div className="bg-blue-50 border border-blue-200 p-4 rounded-xl">
              <p className="text-sm text-blue-800 font-bold mb-2">️ Device Detection</p>
              <p className="text-xs text-blue-700">
                Scanning for ESP32 devices that are currently online but not assigned to any facility.
              </p>
            </div>

            {isDetecting ? (
              <div className="flex flex-col items-center justify-center py-12">
                <RefreshCw size={48} className="text-blue-500 animate-spin mb-4" />
                <p className="text-lg font-bold text-slate-700">Scanning for devices...</p>
                <p className="text-sm text-slate-500 mt-2">Please wait while we detect online devices</p>
              </div>
            ) : detectedDevices.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12">
                <Wifi size={48} className="text-slate-300 mb-4" />
                <p className="text-lg font-bold text-slate-700">No Devices Found</p>
                <p className="text-sm text-slate-500 mt-2 text-center">
                  No online unassigned devices detected.<br/>
                  Make sure your ESP32 devices are powered on and connected to WiFi.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                <p className="text-sm font-bold text-slate-700">
                  Found {detectedDevices.length} online device(s):
                </p>
                <div className="space-y-2 max-h-96 overflow-y-auto">
                  {detectedDevices.map((device) => (
                    <div
                      key={device.device_id}
                      className="p-4 border-2 border-slate-200 rounded-xl hover:border-emerald-500 hover:bg-emerald-50 transition-all cursor-pointer group"
                      onClick={() => handleSelectDetectedDevice(device)}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 bg-emerald-100 rounded-lg flex items-center justify-center">
                            <Cpu size={20} className="text-emerald-600" />
                          </div>
                          <div>
                            <p className="font-bold text-slate-800">{device.device_id}</p>
                            <p className="text-xs text-slate-500">{device.device_name || 'Unnamed Device'}</p>
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge text="online" className="bg-emerald-100 text-emerald-600" />
                          <Badge text={device.device_type || 'ESP32'} className="bg-slate-100 text-slate-600" />
                          <CheckCircle size={18} className="text-emerald-500 group-hover:scale-110 transition-transform" />
                        </div>
                      </div>
                      <div className="mt-2 pt-2 border-t border-slate-100">
                        <p className="text-xs text-slate-500">
                          Last seen: {device.last_seen ? new Date(device.last_seen).toLocaleString() : 'Unknown'}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="flex gap-3 pt-4">
              <button
                onClick={() => {
                  setShowAutoDetectModal(false);
                  handleAutoDetectDevices(); // Refresh detection
                }}
                disabled={isDetecting}
                className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-xl font-bold hover:bg-blue-700 transition-colors disabled:opacity-50"
              >
                {isDetecting ? 'Scanning...' : 'Refresh Detection'}
              </button>
              <button
                onClick={() => setShowAutoDetectModal(false)}
                disabled={isDetecting}
                className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Device Assignment Modal */}
      {showAssignModal && (
        <Modal 
          isOpen={showAssignModal}
          onClose={() => {
            setShowAssignModal(false);
          }} 
          title="Assign Device to Facility"
          maxWidth="max-w-xl"
        >
          <div className="space-y-4">
            <div className="bg-amber-50 border border-amber-200 p-4 rounded-xl">
              <p className="text-sm text-amber-800 font-bold mb-2">ℹ️ Device Assignment</p>
              <p className="text-xs text-amber-700">
                Assign this device to a facility. Once assigned, the device will be linked to the facility and its organization.
              </p>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Device ID
              </label>
              <input
                type="text"
                value={assignFormData.device_id}
                disabled
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm bg-slate-50 text-slate-500"
              />
              <p className="text-xs text-slate-400 mt-1">Device cannot be changed</p>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Device Name
              </label>
              <input
                type="text"
                value={assignFormData.device_name}
                onChange={(e) => setAssignFormData({ ...assignFormData, device_name: e.target.value })}
                placeholder="e.g., Factory A - Main Sensor"
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Facility <span className="text-red-500">*</span>
              </label>
              <select
                value={assignFormData.facility_id}
                onChange={(e) => setAssignFormData({ ...assignFormData, facility_id: e.target.value })}
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
              >
                <option value="">Select a facility...</option>
                {facilities.map((facility) => (
                  <option key={facility.id} value={facility.id}>
                    {facility.name} ({facility.facility_type})
                  </option>
                ))}
              </select>
            </div>

            <div className="flex gap-3 pt-4">
              <button
                onClick={handleAssignDevice}
                disabled={isAssigning}
                className={`flex-1 px-4 py-2 bg-emerald-600 text-white rounded-xl font-bold hover:bg-emerald-700 transition-colors ${isAssigning ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                {isAssigning ? 'Assigning...' : 'Assign to Facility'}
              </button>
              <button
                onClick={() => setShowAssignModal(false)}
                disabled={isAssigning}
                className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Edit Device Modal */}
      {showEditModal && (
        <Modal 
          isOpen={showEditModal}
          onClose={() => {
            setShowEditModal(false);
          }} 
          title={`Edit Device - ${editFormData.device_id}`}
          maxWidth="max-w-xl"
        >
          <div className="space-y-4">
            <div className="bg-blue-50 border border-blue-200 p-4 rounded-xl">
              <p className="text-sm text-blue-800 font-bold mb-2">ℹ️ Edit Device Details</p>
              <p className="text-xs text-blue-700">
                Update the device name, type, or reassign to a different facility.
              </p>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Device ID</label>
              <input type="text" value={editFormData.device_id} disabled className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm bg-slate-50 text-slate-500 font-mono" />
              <p className="text-xs text-slate-400 mt-1">Device ID cannot be changed</p>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Device Name <span className="text-red-500">*</span></label>
              <input
                type="text"
                value={editFormData.device_name}
                onChange={(e) => setEditFormData({ ...editFormData, device_name: e.target.value })}
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Device Type</label>
              <select
                value={editFormData.device_type}
                onChange={(e) => setEditFormData({ ...editFormData, device_type: e.target.value })}
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="esp32">ESP32</option>
                <option value="esp8266">ESP8266</option>
                <option value="raspberry_pi">Raspberry Pi</option>
                <option value="custom">Custom Device</option>
                <option value="multi_sensor_array">Multi-Sensor Array</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Facility</label>
              <select
                value={editFormData.facility_id}
                onChange={(e) => setEditFormData({ ...editFormData, facility_id: e.target.value })}
                className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="">-- No facility --</option>
                {facilities.map((facility) => (
                  <option key={facility.id} value={facility.id}>
                    {facility.name} ({facility.facility_type})
                  </option>
                ))}
              </select>
              <p className="text-xs text-slate-400 mt-1">Leave empty to unassign from facility</p>
            </div>

            <div className="flex gap-3 pt-4">
              <button
                onClick={handleUpdateDevice}
                disabled={isUpdating}
                className={`flex-1 px-4 py-2 bg-blue-600 text-white rounded-xl font-bold hover:bg-blue-700 transition-colors ${isUpdating ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                {isUpdating ? 'Saving...' : 'Save Changes'}
              </button>
              <button
                onClick={() => setShowEditModal(false)}
                disabled={isUpdating}
                className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Delete Confirmation Modal */}
      {showDeleteModal && deviceToDelete && (
        <Modal 
          isOpen={showDeleteModal}
          onClose={() => {
            setShowDeleteModal(false);
            setDeviceToDelete(null);
          }} 
          title="Delete Device"
          maxWidth="max-w-md"
        >
          <div className="space-y-4">
            <div className="bg-red-50 border border-red-200 p-4 rounded-xl">
              <div className="flex items-start gap-3">
                <AlertTriangle size={24} className="text-red-600 flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm text-red-800 font-bold mb-1">Warning: This action cannot be undone</p>
                  <p className="text-xs text-red-700">
                    Deleting this device will permanently remove it from the system. All associated telemetry data will remain in the database.
                  </p>
                </div>
              </div>
            </div>

            <div className="bg-slate-50 p-4 rounded-xl">
              <p className="text-xs text-slate-500 font-bold uppercase tracking-wider mb-2">Device Details</p>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-sm text-slate-600">Device ID:</span>
                  <span className="text-sm font-bold text-slate-800 font-mono">{deviceToDelete.device_id}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-slate-600">Device Name:</span>
                  <span className="text-sm font-bold text-slate-800">{deviceToDelete.device_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-slate-600">Facility:</span>
                  <span className="text-sm font-bold text-slate-800">
                    {deviceToDelete.facility_name || deviceToDelete.facility_id || 'Unassigned'}
                  </span>
                </div>
              </div>
            </div>

            <div className="flex gap-3 pt-2">
              <button
                onClick={confirmDeleteDevice}
                disabled={isDeleting}
                className={`flex-1 px-4 py-2 bg-red-600 text-white rounded-xl font-bold hover:bg-red-700 transition-colors ${isDeleting ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                {isDeleting ? 'Deleting...' : 'Delete Device'}
              </button>
              <button
                onClick={() => {
                  setShowDeleteModal(false);
                  setDeviceToDelete(null);
                }}
                disabled={isDeleting}
                className="flex-1 px-4 py-2 border border-slate-200 text-slate-700 rounded-xl font-bold hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}