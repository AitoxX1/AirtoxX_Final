import { useState } from 'react';
import { User, Mail, Building, ShieldCheck, Lock, Calendar, Phone } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { changePassword } from '../api/auth';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';

export default function ProfilePage({ showToast }) {
  const { user, authToken } = useAuth();
  const [showPasswordModal, setShowPasswordModal] = useState(false);
  const [passwordForm, setPasswordForm] = useState({ oldPassword: '', newPassword: '', confirmPassword: '' });
  const [passwordLoading, setPasswordLoading] = useState(false);
  const [passwordError, setPasswordError] = useState('');

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPasswordLoading(true);
    setPasswordError('');
    try {
      if (!passwordForm.oldPassword || !passwordForm.newPassword || !passwordForm.confirmPassword) throw new Error('Fill all fields');
      if (passwordForm.newPassword !== passwordForm.confirmPassword) throw new Error('Passwords do not match');
      if (passwordForm.newPassword.length < 8) throw new Error('Password must be 8+ characters');
      await changePassword(authToken, passwordForm.oldPassword, passwordForm.newPassword, passwordForm.confirmPassword);
      showToast?.('Password changed successfully!');
      setShowPasswordModal(false);
      setPasswordForm({ oldPassword: '', newPassword: '', confirmPassword: '' });
    } catch (err) {
      setPasswordError(err.message);
    } finally {
      setPasswordLoading(false);
    }
  };

  return (
    <div className="p-8 space-y-6">
      <div>
        <h1 className="text-2xl font-black text-slate-800">My Profile</h1>
        <p className="text-slate-400 text-sm mt-0.5">Manage your account and security settings</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <h3 className="font-black text-slate-800 mb-6 flex items-center gap-2"><User size={18} /> Personal Information</h3>
          <div className="space-y-4">
            <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl">
              <Mail size={16} className="text-slate-400" />
              <div>
                <p className="text-xs text-slate-400 font-bold">Email</p>
                <p className="text-sm font-bold text-slate-700">{user?.email || 'N/A'}</p>
              </div>
            </div>
            <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl">
              <User size={16} className="text-slate-400" />
              <div>
                <p className="text-xs text-slate-400 font-bold">Name</p>
                <p className="text-sm font-bold text-slate-700">{user?.first_name ? `${user.first_name} ${user.last_name || ''}` : 'Not set'}</p>
              </div>
            </div>
            <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl">
              <ShieldCheck size={16} className="text-slate-400" />
              <div>
                <p className="text-xs text-slate-400 font-bold">Role</p>
                <Badge text={user?.role?.replace(/_/g, ' ') || 'N/A'} className="bg-blue-100 text-blue-600" />
              </div>
            </div>
            <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl">
              <Building size={16} className="text-slate-400" />
              <div>
                <p className="text-xs text-slate-400 font-bold">Organization</p>
                <p className="text-sm font-bold text-slate-700">{user?.organization_name || 'N/A'}</p>
              </div>
            </div>
            <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl">
              <Calendar size={16} className="text-slate-400" />
              <div>
                <p className="text-xs text-slate-400 font-bold">Member Since</p>
                <p className="text-sm font-bold text-slate-700">{user?.date_joined ? new Date(user.date_joined).toLocaleDateString() : 'N/A'}</p>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-slate-900 rounded-2xl p-6 text-white flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-4">
              <Lock size={18} className="text-emerald-400" />
              <h3 className="font-black">Account Security</h3>
            </div>
            <p className="text-slate-400 text-sm">Passwords must be updated every 90 days as per Government Environmental Policy directive No. 2023-EPA-14.</p>
          </div>
          <div className="mt-6 space-y-3">
            <div className="bg-white/5 border border-white/10 rounded-xl p-3 flex items-center justify-between">
              <span className="text-xs text-slate-400 font-bold">2FA Authentication</span>
              <span className="text-xs text-emerald-400 font-bold">Enabled</span>
            </div>
            <div className="bg-white/5 border border-white/10 rounded-xl p-3 flex items-center justify-between">
              <span className="text-xs text-slate-400 font-bold">Session Timeout</span>
              <span className="text-xs text-slate-300 font-bold">30 min</span>
            </div>
            <button onClick={() => setShowPasswordModal(true)} className="w-full mt-2 border border-emerald-500/30 text-emerald-400 rounded-xl py-2.5 text-sm font-bold hover:bg-emerald-500/10 transition-colors">
              Change Password
            </button>
          </div>
        </div>
      </div>

      <Modal isOpen={showPasswordModal} onClose={() => setShowPasswordModal(false)} title="Change Password">
        <form onSubmit={handlePasswordChange} className="p-6 space-y-4">
          {passwordError && <div className="bg-red-50 border border-red-200 p-3 rounded-xl"><p className="text-red-700 text-sm font-semibold">{passwordError}</p></div>}
          <div>
            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Current Password</label>
            <input type="password" value={passwordForm.oldPassword} onChange={e => setPasswordForm({ ...passwordForm, oldPassword: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">New Password</label>
            <input type="password" value={passwordForm.newPassword} onChange={e => setPasswordForm({ ...passwordForm, newPassword: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-1.5">Confirm New Password</label>
            <input type="password" value={passwordForm.confirmPassword} onChange={e => setPasswordForm({ ...passwordForm, confirmPassword: e.target.value })} className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm" />
          </div>
          <button type="submit" disabled={passwordLoading} className="w-full bg-emerald-600 text-white py-3 rounded-xl font-bold hover:bg-emerald-700 disabled:opacity-50">
            {passwordLoading ? 'Updating...' : 'Update Password'}
          </button>
        </form>
      </Modal>
    </div>
  );
}
