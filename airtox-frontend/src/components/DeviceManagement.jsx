import { useState, useEffect } from 'react';
import { Cpu, Wifi, Battery, Clock, MapPin, Settings, Plus, Search, Filter, AlertTriangle, CheckCircle, XCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { registerSensorDevice, getSensorDevices } from '../api/telemetry';
import { Badge } from './ui/Badge';
import { Modal } from './ui/Modal';

const DeviceManagement = ({ showToast }) => {
  const { authToken, user } = useAuth();
  const [devices, setDevices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showRegisterModal, setShowRegisterModal] = useState(false);
  const [registerData, setRegisterData] = useState({
    device_id: '',
    device_name: '',
    device_type: 'esp32',
    facility_id: ''
  });
  const [facilities, setFacilities] = useState([]);

  // Fetch devices
  useEffect(() => {
    const fetchDevices = async () => {
      try {
        setLoading(true);
        const data = await getSensorDevices(authToken);
        setDevices(data.data || []);
      } catch (error) {
        console.error('Failed to fetch devices:', error);
        showToast?.('Failed to fetch devices', 'error');
      } finally {
        setLoading(false);
      }
    };

    // In a real app, you'd fetch facilities from the API
    // For now, we'll use mock facilities
    setFacilities([
      { id: 'facility-1', name: 'Industrial Plant A', zone: 'Zone 1' },
      { id: 'facility-2', name: 'Chemical Factory B', zone: 'Zone 2' },
      { id: 'facility-3', name: 'Steel Mill C', zone: 'Zone 3' }
    ]);

    fetchDevices();
  }, [authToken]);

  const handleRegisterDevice = async () => {
    try {
      const result = await registerSensorDevice(authToken, registerData);
      if (result.status === 'success') {
        showToast?.(`Device registered successfully! Secret: ${result.data.device_secret}`, 'success');
        setShowRegisterModal(false);
        setRegisterData({ device_id: '', device_name: '', device_type: 'esp32', facility_id: '' });
        
        // Refresh the device list
        const data = await getSensorDevices(authToken);
        setDevices(data.data || []);
      }
    } catch (error) {
      console.error('Registration failed:', error);
      showToast?.(`Registration failed: ${error.message}`, 'error');
    }
  };

  const getDeviceStatusColor = (isOnline) => {
    return isOnline 
      ? 'bg-emerald-100 text-emerald-600' 
      : 'bg-red-100 text-red-600';
  };

  const getDeviceTypeIcon = (type) => {
    switch(type) {
      case 'esp32': return <Cpu size={16} />;
      case 'esp8266': return <Wifi size={16} />;
      case 'raspberry_pi': return <Settings size={16} />;
      default: return <Cpu size={16} />;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-black text-slate-800">Sensor Device Management</h2>
          <p className="text-slate-400 text-sm mt-0.5">Register and manage individual sensor devices</p>
        </div>
        <button
          onClick={() => setShowRegisterModal(true)}
          className="bg-emerald-600 text-white px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 hover:bg-emerald-700 transition-colors"
        >
          <Plus size={16} /> Register Device
        </button>
      </div>

      {loading ? (
        <div className="bg-white p-12 rounded-2xl border border-slate-100 text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-500 mx-auto"></div>
          <p className="mt-4 text-slate-400">Loading devices...</p>
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left min-w-[800px]">
              <thead className="bg-slate-50 border-b border-slate-100">
                <tr>
                  {['Device ID', 'Name', 'Type', 'Facility', 'Status', 'Last Seen', 'Actions'].map(header => (
                    <th key={header} className="px-5 py-4 text-[10px] font-black text-slate-400 uppercase tracking-widest whitespace-nowrap">
                      {header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {devices.length === 0 ? (
                  <tr>
                    <td colSpan="7" className="px-5 py-12 text-center text-slate-400">
                      <Cpu size={32} className="mx-auto mb-3 text-slate-300" />
                      <p className="font-bold">No devices registered</p>
                      <p className="text-xs mt-1">Register your first sensor device to begin monitoring</p>
                    </td>
                  </tr>
                ) : (
                  devices.map((device) => (
                    <tr key={device.id} className="hover:bg-slate-50/50 transition-colors">
                      <td className="px-5 py-4 font-mono font-bold text-slate-700 text-sm">{device.device_id}</td>
                      <td className="px-5 py-4">
                        <div className="font-bold text-slate-800">{device.device_name}</div>
                        <div className="text-xs text-slate-400 flex items-center gap-1">
                          {getDeviceTypeIcon(device.device_type)}
                          <span className="capitalize">{device.device_type}</span>
                        </div>
                      </td>
                      <td className="px-5 py-4 text-sm text-slate-600 capitalize">{device.device_type}</td>
                      <td className="px-5 py-4">
                        <div className="font-bold text-slate-700">{device.facility_name || device.facility_id || 'Unassigned'}</div>
                        <div className="text-xs text-slate-400 flex items-center gap-1">
                          <MapPin size={10} /> {device.facility_name ? 'Assigned' : 'Unassigned'}
                        </div>
                      </td>
                      <td className="px-5 py-4">
                        <Badge 
                          text={device.is_online ? 'Online' : 'Offline'} 
                          className={getDeviceStatusColor(device.is_online)} 
                        />
                      </td>
                      <td className="px-5 py-4 text-xs text-slate-500">
                        {device.last_seen ? new Date(device.last_seen).toLocaleString() : 'Never'}
                      </td>
                      <td className="px-5 py-4">
                        <div className="flex gap-2">
                          <button className="bg-slate-100 hover:bg-slate-200 text-slate-600 p-2 rounded-lg transition-colors" title="Configure">
                            <Settings size={14} />
                          </button>
                          <button className="bg-blue-50 hover:bg-blue-100 text-blue-600 p-2 rounded-lg transition-colors" title="Details">
                            <Search size={14} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Register Device Modal */}
      {showRegisterModal && (
        <Modal 
          isOpen={showRegisterModal} 
          onClose={() => {
            setShowRegisterModal(false);
            setRegisterData({ device_id: '', device_name: '', device_type: 'esp32', facility_id: '' });
          }} 
          title="Register New Sensor Device"
        >
          <div className="p-6 space-y-4">
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-2">Device ID *</label>
              <input
                type="text"
                value={registerData.device_id}
                onChange={(e) => setRegisterData({...registerData, device_id: e.target.value})}
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-700 focus:outline-none focus:border-emerald-500 transition-all"
                placeholder="Unique device identifier (e.g. esp32-001)"
              />
            </div>
            
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-2">Device Name *</label>
              <input
                type="text"
                value={registerData.device_name}
                onChange={(e) => setRegisterData({...registerData, device_name: e.target.value})}
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-700 focus:outline-none focus:border-emerald-500 transition-all"
                placeholder="Descriptive name for the device"
              />
            </div>
            
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-2">Device Type</label>
              <select
                value={registerData.device_type}
                onChange={(e) => setRegisterData({...registerData, device_type: e.target.value})}
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-700 focus:outline-none focus:border-emerald-500 transition-all"
              >
                <option value="esp32">ESP32</option>
                <option value="esp8266">ESP8266</option>
                <option value="raspberry_pi">Raspberry Pi</option>
                <option value="custom">Custom Device</option>
                <option value="multi_sensor_array">Multi-Sensor Array</option>
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-bold text-slate-700 mb-2">Facility *</label>
              <select
                value={registerData.facility_id}
                onChange={(e) => setRegisterData({...registerData, facility_id: e.target.value})}
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-700 focus:outline-none focus:border-emerald-500 transition-all"
              >
                <option value="">Select a facility</option>
                {facilities.map(facility => (
                  <option key={facility.id} value={facility.id}>{facility.name} ({facility.zone})</option>
                ))}
              </select>
            </div>
            
            <div className="pt-4 flex gap-3">
              <button
                onClick={handleRegisterDevice}
                className="flex-1 bg-emerald-600 text-white py-3 rounded-xl font-bold hover:bg-emerald-700 transition-colors"
              >
                Register Device
              </button>
              <button
                onClick={() => {
                  setShowRegisterModal(false);
                  setRegisterData({ device_id: '', device_name: '', device_type: 'esp32', facility_id: '' });
                }}
                className="flex-1 px-4 py-3 border border-slate-200 text-slate-700 rounded-xl font-bold"
              >
                Cancel
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};

export default DeviceManagement;