import { useState, useEffect } from 'react';
import { Palette, Type, Bell, Moon, Sun, Mail, Save, Send, Eye, EyeOff, RefreshCw, ShieldAlert, Globe, Key } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getEmailConfig, updateEmailConfig, testEmailConfig } from '../api/violations';

export default function SettingsPage({ fontSize, setFontSize, isDarkMode, setIsDarkMode, showToast }) {
  const { authToken, user } = useAuth();

  const canManageEmail = user?.role === 'super_admin' || user?.role === 'epa_authority';

  // Email config state
  const [emailConfig, setEmailConfig] = useState(null);
  const [emailForm, setEmailForm] = useState({
    email_enabled: false,
    smtp_host: 'smtp.gmail.com',
    smtp_port: 587,
    smtp_username: '',
    smtp_password: '',
    from_email: '',
    from_name: 'AirToxX System',
    iqair_api_key: '',
  });
  const [showPassword, setShowPassword] = useState(false);
  const [emailLoading, setEmailLoading] = useState(false);
  const [emailSaving, setEmailSaving] = useState(false);
  const [emailChanged, setEmailChanged] = useState(false);
  const [emailTesting, setEmailTesting] = useState(false);

  // Fetch email config
  const fetchEmailConfig = async () => {
    if (!authToken || !canManageEmail) return;
    setEmailLoading(true);
    try {
      const config = await getEmailConfig(authToken);
      setEmailConfig(config);
      setEmailForm({
        email_enabled: config.email_enabled || false,
        smtp_host: config.smtp_host || 'smtp.gmail.com',
        smtp_port: config.smtp_port || 587,
        smtp_username: config.smtp_username || '',
        smtp_password: '',
        from_email: config.from_email || '',
        from_name: config.from_name || 'AirToxX System',
        iqair_api_key: config.iqair_api_key || '',
      });
    } catch (err) {
      console.error('Error fetching email config:', err);
    } finally {
      setEmailLoading(false);
    }
  };

  useEffect(() => {
    if (authToken && canManageEmail) {
      fetchEmailConfig();
    }
  }, [authToken, user?.role]);

  const handleEmailSave = async () => {
    setEmailSaving(true);
    try {
      // Only send changed fields
      const payload = {};
      if (emailForm.email_enabled !== emailConfig?.email_enabled) {
        payload.email_enabled = emailForm.email_enabled;
      }
      if (emailForm.smtp_host !== emailConfig?.smtp_host) {
        payload.smtp_host = emailForm.smtp_host;
      }
      if (emailForm.smtp_port !== emailConfig?.smtp_port) {
        payload.smtp_port = emailForm.smtp_port;
      }
      if (emailForm.smtp_username !== emailConfig?.smtp_username) {
        payload.smtp_username = emailForm.smtp_username;
      }
      if (emailForm.smtp_password) {
        payload.smtp_password = emailForm.smtp_password;
      }
      if (emailForm.from_email !== emailConfig?.from_email) {
        payload.from_email = emailForm.from_email;
      }
      if (emailForm.from_name !== emailConfig?.from_name) {
        payload.from_name = emailForm.from_name;
      }

      // Always include IQAir API key
      payload.iqair_api_key = emailForm.iqair_api_key;

      // Always send the toggle state
      payload.email_enabled = emailForm.email_enabled;

      const result = await updateEmailConfig(authToken, payload);
      setEmailConfig(result.config);
      setEmailChanged(false);
      // Don't keep password in state after save
      setEmailForm(prev => ({ ...prev, smtp_password: '' }));
    } catch (err) {
      console.error('Error saving email config:', err);
    } finally {
      setEmailSaving(false);
    }
  };

  const handleFieldChange = (field, value) => {
    setEmailForm(prev => ({ ...prev, [field]: value }));
    setEmailChanged(true);
  };

  const handleTestEmail = async () => {
    setEmailTesting(true);
    try {
      const result = await testEmailConfig(authToken);
      showToast?.(result.message || 'Test email sent successfully', 'success');
    } catch (err) {
      showToast?.(err.message || 'Failed to send test email', 'error');
    } finally {
      setEmailTesting(false);
    }
  };

  const bgClass = isDarkMode ? 'bg-slate-800 border-slate-700' : 'bg-white border-slate-100';
  const textClass = isDarkMode ? 'text-white' : 'text-slate-800';
  const labelClass = isDarkMode ? 'text-slate-300' : 'text-slate-500';
  const inputClass = isDarkMode
    ? 'bg-slate-700 border-slate-600 text-white placeholder-slate-400'
    : 'bg-white border-slate-200 text-slate-700 placeholder-slate-400';

  return (
    <div className={`p-8 space-y-6 ${isDarkMode ? 'bg-slate-900' : ''}`}>
      <div>
        <h1 className={`text-2xl font-black ${textClass}`}>Settings</h1>
        <p className={`text-sm mt-0.5 text-slate-400`}>Customize your application experience</p>
      </div>

      {/* Appearance */}
      <div className={`p-6 rounded-2xl border shadow-sm ${bgClass}`}>
        <h3 className={`font-black mb-4 flex items-center gap-2 ${textClass}`}><Palette size={18} /> Appearance</h3>
        <div className="space-y-4">
          <div className={`flex items-center justify-between p-4 rounded-xl ${isDarkMode ? 'bg-slate-700' : 'bg-slate-50'}`}>
            <div className="flex items-center gap-3">
              {isDarkMode ? <Moon size={18} className="text-slate-300" /> : <Sun size={18} className="text-amber-500" />}
              <div>
                <p className={`font-bold text-sm ${isDarkMode ? 'text-white' : 'text-slate-700'}`}>Dark Mode</p>
                <p className={`text-xs text-slate-400`}>Toggle dark/light theme</p>
              </div>
            </div>
            <button onClick={() => setIsDarkMode(!isDarkMode)} className={`w-12 h-6 rounded-full transition-colors ${isDarkMode ? 'bg-emerald-500' : 'bg-slate-300'}`}>
              <div className={`w-5 h-5 bg-white rounded-full shadow-sm transition-transform ${isDarkMode ? 'translate-x-6' : 'translate-x-0.5'}`} />
            </button>
          </div>

          <div className={`flex items-center justify-between p-4 rounded-xl ${isDarkMode ? 'bg-slate-700' : 'bg-slate-50'}`}>
            <div className="flex items-center gap-3">
              <Type size={18} className={isDarkMode ? 'text-slate-300' : 'text-slate-600'} />
              <div>
                <p className={`font-bold text-sm ${isDarkMode ? 'text-white' : 'text-slate-700'}`}>Font Size</p>
                <p className={`text-xs text-slate-400`}>Adjust text size</p>
              </div>
            </div>
            <select value={fontSize} onChange={e => setFontSize(e.target.value)} className={`px-3 py-1.5 border rounded-lg text-sm font-bold ${inputClass}`}>
              <option value="small">Small</option>
              <option value="medium">Medium</option>
              <option value="large">Large</option>
            </select>
          </div>
        </div>
      </div>

      {/* Notifications */}
      <div className={`p-6 rounded-2xl border shadow-sm ${bgClass}`}>
        <h3 className={`font-black mb-4 flex items-center gap-2 ${textClass}`}><Bell size={18} /> Notifications</h3>
        <div className="space-y-4">
          {[
            { label: 'Violation Alerts', desc: 'Receive alerts for new violations' },
            { label: 'Appeal Updates', desc: 'Get notified on appeal status changes' },
            { label: 'System Announcements', desc: 'Platform updates and maintenance' },
          ].map((item, i) => (
            <div key={i} className={`flex items-center justify-between p-4 rounded-xl ${isDarkMode ? 'bg-slate-700' : 'bg-slate-50'}`}>
              <div>
                <p className={`font-bold text-sm ${isDarkMode ? 'text-white' : 'text-slate-700'}`}>{item.label}</p>
                <p className="text-xs text-slate-400">{item.desc}</p>
              </div>
              <div className={`w-12 h-6 rounded-full ${isDarkMode ? 'bg-emerald-600' : 'bg-emerald-500'}`}>
                <div className="w-5 h-5 bg-white rounded-full shadow-sm translate-x-6" />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Email Notifications Configuration - Super Admin & EPA Only */}
      {canManageEmail && (
        <div className={`p-6 rounded-2xl border shadow-sm ${bgClass}`}>
          <div className="flex items-center justify-between mb-4">
            <h3 className={`font-black flex items-center gap-2 ${textClass}`}>
              <Mail size={18} className="text-blue-500" /> Email Notifications
            </h3>
            <button
              onClick={fetchEmailConfig}
              disabled={emailLoading}
              className="flex items-center gap-1.5 text-xs text-slate-500 border border-slate-200 rounded-lg px-3 py-1.5 hover:bg-slate-50 transition-colors disabled:opacity-50"
            >
              <RefreshCw size={12} className={emailLoading ? 'animate-spin' : ''} />
              {emailLoading ? 'Loading...' : 'Refresh'}
            </button>
          </div>
          <p className={`text-xs mb-4 ${isDarkMode ? 'text-slate-400' : 'text-slate-400'}`}>
            Configure SMTP settings to send violation and appeal notifications to organization email addresses.
            Emails will only be sent when the toggle below is enabled.
          </p>

          <div className={`flex items-center justify-between p-4 rounded-xl mb-4 ${isDarkMode ? 'bg-slate-700' : 'bg-slate-50'}`}>
            <div className="flex items-center gap-3">
              <Send size={18} className={emailForm.email_enabled ? 'text-emerald-500' : 'text-slate-400'} />
              <div>
                <p className={`font-bold text-sm ${isDarkMode ? 'text-white' : 'text-slate-700'}`}>
                  {emailForm.email_enabled ? 'Email Sending Active' : 'Email Sending Disabled'}
                </p>
                <p className="text-xs text-slate-400">
                  {emailForm.email_enabled
                    ? 'Violation and appeal notifications will be sent via SMTP'
                    : 'Toggle on to send violation and appeal email notifications'}
                </p>
              </div>
            </div>
            <button
              onClick={() => handleFieldChange('email_enabled', !emailForm.email_enabled)}
              className={`w-14 h-7 rounded-full transition-colors relative ${emailForm.email_enabled ? 'bg-emerald-500' : 'bg-slate-300'}`}
            >
              <div className={`w-6 h-6 bg-white rounded-full shadow-sm absolute top-0.5 transition-transform ${emailForm.email_enabled ? 'translate-x-7' : 'translate-x-0.5'}`} />
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* SMTP Host */}
            <div>
              <label className={`block text-xs font-bold uppercase tracking-wider mb-1.5 ${labelClass}`}>SMTP Host</label>
              <input
                type="text"
                value={emailForm.smtp_host}
                onChange={e => handleFieldChange('smtp_host', e.target.value)}
                className={`w-full px-3 py-2 border rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${inputClass}`}
                placeholder="smtp.gmail.com"
              />
            </div>

            {/* SMTP Port */}
            <div>
              <label className={`block text-xs font-bold uppercase tracking-wider mb-1.5 ${labelClass}`}>SMTP Port</label>
              <input
                type="number"
                value={emailForm.smtp_port}
                onChange={e => handleFieldChange('smtp_port', parseInt(e.target.value))}
                className={`w-full px-3 py-2 border rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${inputClass}`}
                placeholder="587"
              />
            </div>

            {/* SMTP Username */}
            <div>
              <label className={`block text-xs font-bold uppercase tracking-wider mb-1.5 ${labelClass}`}>SMTP Username</label>
              <input
                type="text"
                value={emailForm.smtp_username}
                onChange={e => handleFieldChange('smtp_username', e.target.value)}
                className={`w-full px-3 py-2 border rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${inputClass}`}
                placeholder="your-email@gmail.com"
              />
            </div>

            {/* SMTP Password */}
            <div>
              <label className={`block text-xs font-bold uppercase tracking-wider mb-1.5 ${labelClass}`}>SMTP Password</label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={emailForm.smtp_password}
                  onChange={e => handleFieldChange('smtp_password', e.target.value)}
                  className={`w-full px-3 py-2 border rounded-xl text-sm pr-10 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${inputClass}`}
                  placeholder={emailConfig?.smtp_password?.includes('*') ? '•••••••• (unchanged)' : 'Enter password'}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            {/* From Email */}
            <div>
              <label className={`block text-xs font-bold uppercase tracking-wider mb-1.5 ${labelClass}`}>From Email</label>
              <input
                type="email"
                value={emailForm.from_email}
                onChange={e => handleFieldChange('from_email', e.target.value)}
                className={`w-full px-3 py-2 border rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${inputClass}`}
                placeholder="noreply@airtoxx.com"
              />
            </div>

            {/* From Name */}
            <div>
              <label className={`block text-xs font-bold uppercase tracking-wider mb-1.5 ${labelClass}`}>From Name</label>
              <input
                type="text"
                value={emailForm.from_name}
                onChange={e => handleFieldChange('from_name', e.target.value)}
                className={`w-full px-3 py-2 border rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${inputClass}`}
                placeholder="AirToxX System"
              />
            </div>
          </div>

          <div className="flex items-center justify-between mt-6 pt-4 border-t border-slate-200">
            <div className="flex items-center gap-2">
              <div className={`w-2 h-2 rounded-full ${emailForm.email_enabled ? 'bg-emerald-500' : 'bg-slate-400'}`} />
              <span className={`text-xs ${isDarkMode ? 'text-slate-400' : 'text-slate-500'}`}>
                {emailForm.email_enabled ? 'Emails will be sent when violations occur or appeals are decided' : 'Email sending is disabled'}
              </span>
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={handleTestEmail}
                disabled={emailTesting}
                className="flex items-center gap-2 bg-emerald-600 text-white px-4 py-2.5 rounded-xl font-bold text-sm hover:bg-emerald-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Send size={15} />
                {emailTesting ? 'Sending...' : 'Test Email'}
              </button>
              <button
                onClick={handleEmailSave}
                disabled={emailSaving || !emailChanged}
                className="flex items-center gap-2 bg-blue-600 text-white px-5 py-2.5 rounded-xl font-bold text-sm hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Save size={15} />
                {emailSaving ? 'Saving...' : 'Save Configuration'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* IQAir API Configuration - Super Admin & EPA Only */}
      {canManageEmail && (
        <div className={`p-6 rounded-2xl border shadow-sm ${bgClass}`}>
          <h3 className={`font-black mb-4 flex items-center gap-2 ${textClass}`}>
            <Globe size={18} className="text-purple-500" /> IQAir API Configuration
          </h3>
          <p className={`text-xs mb-4 ${isDarkMode ? 'text-slate-400' : 'text-slate-400'}`}>
            Enter your IQAir AirVisual API key to enable reference AQI data from IQAir stations nationwide.
            <a href="https://api-docs.iqair.com/" target="_blank" rel="noopener noreferrer" className="text-blue-500 hover:underline ml-1">
              Get your free API key here
            </a>
          </p>
          <div>
            <label className={`block text-xs font-bold uppercase tracking-wider mb-1.5 ${labelClass}`}>
              <Key size={14} className="inline mr-1" /> IQAir API Key
            </label>
            <div className="flex gap-3">
              <input
                type="text"
                value={emailForm.iqair_api_key || ''}
                onChange={e => handleFieldChange('iqair_api_key', e.target.value)}
                className={`flex-1 px-3 py-2 border rounded-xl text-sm font-mono focus:ring-2 focus:ring-purple-500 focus:border-purple-500 ${inputClass}`}
                placeholder="Enter your IQAir API key..."
              />
              <button
                onClick={handleEmailSave}
                disabled={emailSaving || !emailChanged}
                className="flex items-center gap-2 bg-purple-600 text-white px-4 py-2 rounded-xl font-bold text-sm hover:bg-purple-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Save size={15} />
                {emailSaving ? 'Saving...' : 'Save'}
              </button>
            </div>
            <p className={`text-xs mt-1.5 ${isDarkMode ? 'text-slate-500' : 'text-slate-400'}`}>
              After saving, you can assign IQAir cities to facilities using the "IQAir Sensor Locator" field in the Create Facility form.
            </p>
          </div>
        </div>
      )}

      {/* Access denied for non-admin users */}
      {!canManageEmail && user?.role && (
        <div className={`p-6 rounded-2xl border shadow-sm ${bgClass}`}>
          <div className="flex items-center gap-3 text-slate-400">
            <ShieldAlert size={18} />
            <p className="text-sm">Email notification settings are available for Super Admin and EPA Authority only.</p>
          </div>
        </div>
      )}
    </div>
  );
}
