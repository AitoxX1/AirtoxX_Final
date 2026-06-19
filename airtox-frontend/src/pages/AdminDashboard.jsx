import { useState, useEffect, useCallback } from 'react';
import { User, ShieldCheck, Cpu, AlertTriangle, UserPlus, RefreshCw } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getAllUsers, getSystemStats } from '../api/users';
import { getAllOrganizations } from '../api/organizations';
import { StatCard } from '../components/ui/StatCard';
import { Badge } from '../components/ui/Badge';

export default function AdminDashboardPage({ setView, showToast }) {
  const { authToken } = useAuth();
  const [users, setUsers] = useState([]);
  const [systemStats, setSystemStats] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    if (!authToken) return;
    setLoading(true);
    try {
      const [usersData, statsData] = await Promise.all([
        getAllUsers(authToken),
        getSystemStats(authToken),
      ]);
      console.log("🚀 STATS DATA FROM BACKEND:", statsData);
      setUsers(usersData.users || usersData.results || usersData.data?.users || []);
      setSystemStats(statsData);
    } catch (err) {
      console.error('Error fetching admin dashboard data:', err);
      setUsers([]);
      setSystemStats(null);
    } finally { setLoading(false); }
  }, [authToken]);

  useEffect(() => { fetchData(); }, [fetchData]);

  // const stats = systemStats?.data || systemStats || {};
  // Handle various nesting levels (Axios wrapper, success/data wrapper, etc.)
  const stats = systemStats?.data?.data || systemStats?.data || systemStats || {};

  return (
    <div className="p-8 space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-black text-slate-800">Super Admin Dashboard</h1>
          <p className="text-slate-400 text-sm mt-0.5">Manage users, organizations, and system-wide settings</p>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={() => setView?.('users')} className="flex items-center gap-2 px-4 py-2 bg-emerald-500 text-white rounded-xl text-sm font-bold hover:bg-emerald-600 transition-colors">
            <UserPlus size={16} /> Manage Users
          </button>
        </div>
      </div>

      {systemStats && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-5">
          <StatCard label="Total Users" value={stats.total_users || 0} icon={User} color="text-blue-600" bg="bg-blue-50" />
          <StatCard label="Total Organizations" value={stats.total_organizations || 0} icon={ShieldCheck} color="text-emerald-600" bg="bg-emerald-50" />
          <StatCard label="Devices" value={stats.active_sensors || 0} icon={Cpu} color="text-violet-600" bg="bg-violet-50" />
          <StatCard label="Pending Violations" value={stats.open_violations || 0} icon={AlertTriangle} color="text-red-600" bg="bg-red-50" />
        </div>
      )}

      <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-base font-black text-slate-800">User Management</h2>
          <Badge text={`${users.length} users`} className="bg-slate-100 text-slate-600" />
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-8">
            <RefreshCw size={24} className="animate-spin text-slate-400" />
          </div>
        ) : (
          <div className="space-y-3">
            {users.slice(0, 10).map((u) => (
              <div key={u.id} className="flex items-center justify-between p-4 border border-slate-100 rounded-xl hover:bg-slate-50 transition-colors">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-emerald-100 rounded-full flex items-center justify-center">
                    <User size={16} className="text-emerald-600" />
                  </div>
                  <div>
                    <p className="font-bold text-slate-800">{u.first_name ? `${u.first_name} ${u.last_name || ''}` : u.email}</p>
                    <p className="text-xs text-slate-400">{u.email} · {u.role?.replace(/_/g, ' ')}</p>
                  </div>
                </div>
                <Badge text={u.is_active ? 'Active' : 'Inactive'} className={u.is_active ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600'} />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
