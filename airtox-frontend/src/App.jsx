import React, { useState, useEffect, useCallback } from 'react';
import { LogOut, Bell } from 'lucide-react';
import { useAuth } from './context/AuthContext';
import Sidebar from './components/layout/Sidebar';
import { useToast, ToastContainer } from './components/ui/Toast';
import { FONT_SIZE_MAP } from './utils/styles';

import LoginPage from './pages/Login';
import DashboardPage from './pages/Dashboard';
import OwnerDashboardPage from './pages/OwnerDashboard';
import AdminDashboardPage from './pages/AdminDashboard';
import EnforcementDashboardPage from './pages/EnforcementDashboard';
import ViolationsPage from './pages/Violations';
import FinesPage from './pages/Fines';
import AlertsPage from './pages/Alerts';
import AppealManagementPage from './pages/AppealManagement';
import MyAppealsPage from './pages/MyAppeals';
import SensorsPage from './pages/Sensors';
import HistoricalDataPage from './pages/HistoricalData';
import RegulatoryReportsPage from './pages/RegulatoryReports';
import ProfilePage from './pages/Profile';
import SettingsPage from './pages/Settings';
import HelpPage from './pages/Help';
import OrganizationsPage from './pages/Organizations';
import UsersPage from './pages/Users';
import ZonesPage from './pages/Zones';
import FacilityManagersPage from './pages/FacilityManagers';
import RolePermissionsPage from './pages/RolePermissions';
import AQIBreakpointsPage from './pages/AQIBreakpoints';
import PEQSThresholdsPage from './pages/PEQSThresholds';
import FuzzyConfigPage from './pages/FuzzyConfig';
import EPADashboardPage from './pages/EPADashboard';

export default function App() {
  const { authToken, user, isAuthenticated, logout } = useAuth();
  const { toasts, showToast, removeToast } = useToast();

  const [view, setView] = useState('login');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [fontSize, setFontSize] = useState('medium');
  const [isDarkMode, setIsDarkMode] = useState(false);

  // Apply dark mode class to html element
  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDarkMode]);

  useEffect(() => {
    if (authToken && view === 'login') {
      const roleRedirects = {
        'facility_owner': 'owner-dashboard',
        'super_admin': 'admin-dashboard',
        'epa_authority': 'epa-dashboard',
        'enforcement_officer': 'enforcement' // <-- Changed from 'enforcement-dashboard'
      };

      const defaultView = roleRedirects[user?.role] || 'dashboard';
      
      setView(defaultView);
    }
    if (!authToken) setView('login');
  }, [authToken, user, view]);

  const fontClass = FONT_SIZE_MAP[fontSize]?.base || 'text-sm';

  const handleNavigate = useCallback((newView) => {
    setView(newView);
  }, []);

  const handleLogout = useCallback(async () => {
    await logout();
    setView('login');
    showToast('Logged out successfully');
  }, [logout, showToast]);

  if (!isAuthenticated) {
    return <LoginPage />;
  }

  return (
    <div className={`min-h-screen flex ${isDarkMode ? 'bg-slate-900' : 'bg-slate-50'}`}>
      {/* Mobile Overlay */}
      {mobileMenuOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Sidebar - Hidden on mobile unless menu is open */}
      <div className={`fixed lg:static inset-y-0 left-0 z-50 transform transition-transform duration-300 lg:transform-none ${
        mobileMenuOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
      }`}>
        <Sidebar
          user={user}
          currentView={view}
          onNavigate={(newView) => {
            handleNavigate(newView);
            setMobileMenuOpen(false);
          }}
          collapsed={sidebarCollapsed}
          onToggle={() => setSidebarCollapsed(!sidebarCollapsed)}
          isDarkMode={isDarkMode}
        />
      </div>

      <div className="flex-1 flex flex-col min-w-0">
        <header className={`px-4 sm:px-6 py-3 flex items-center justify-between ${isDarkMode ? 'bg-slate-800 border-b border-slate-700' : 'bg-white border-b border-slate-100'}`}>
          <div className="flex items-center gap-3">
            {/* Mobile Menu Button */}
            <button 
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="lg:hidden p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
            <h2 className={`font-black ${isDarkMode ? 'text-white' : 'text-slate-800'} text-base sm:text-lg truncate`}>
              {view.charAt(0).toUpperCase() + view.slice(1).replace(/_/g, ' ')}
            </h2>
          </div>
          <div className="flex items-center gap-2 sm:gap-3">
            <button onClick={() => showToast('No new notifications')} className="relative p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors">
              <Bell size={18} className="text-slate-500" />
            </button>
            <button onClick={handleLogout} className="flex items-center gap-2 text-xs sm:text-sm text-red-500 font-bold hover:bg-red-50 dark:hover:bg-red-900/20 px-2 sm:px-3 py-2 rounded-xl transition-colors">
              <LogOut size={16} /> <span className="hidden sm:inline">Logout</span>
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto">
          <div className="p-4 sm:p-6 lg:p-8">
            {view === 'dashboard' && <DashboardPage onNavigate={handleNavigate} showToast={showToast} />}
            {view === 'owner-dashboard' && <OwnerDashboardPage onNavigate={handleNavigate} />}
            {view === 'admin-dashboard' && <AdminDashboardPage setView={setView} showToast={showToast} />}
            {view === 'enforcement' && <EnforcementDashboardPage showToast={showToast} onNavigate={handleNavigate} />}
            {view === 'violations' && <ViolationsPage showToast={showToast} />}
            {view === 'fines' && <FinesPage showToast={showToast} />}
            {view === 'alerts' && <AlertsPage showToast={showToast} />}
            {view === 'appeals' && <AppealManagementPage showToast={showToast} isDarkMode={isDarkMode} />}
            {view === 'my-appeals' && <MyAppealsPage />}
            {view === 'sensors' && <SensorsPage showToast={showToast} />}
            {view === 'historical' && <HistoricalDataPage showToast={showToast} />}
            {view === 'regulatory' && <RegulatoryReportsPage showToast={showToast} />}
            {view === 'managers' && <FacilityManagersPage showToast={showToast} />}
            {view === 'profile' && <ProfilePage showToast={showToast} />}
            {view === 'settings' && <SettingsPage fontSize={fontSize} setFontSize={setFontSize} isDarkMode={isDarkMode} setIsDarkMode={setIsDarkMode} />}
            {view === 'help' && <HelpPage />}
            {view === 'organizations' && <OrganizationsPage showToast={showToast} />}
            {view === 'users' && <UsersPage showToast={showToast} />}
            {view === 'zones' && <ZonesPage showToast={showToast} />}
            {view === 'permissions' && <RolePermissionsPage showToast={showToast} />}
            {view === 'aqi-breakpoints' && <AQIBreakpointsPage />}
            {view === 'peqs-thresholds' && <PEQSThresholdsPage />}
            {view === 'fuzzy-config' && <FuzzyConfigPage />}
            {view === 'epa-dashboard' && <EPADashboardPage onNavigate={handleNavigate} showToast={showToast} />}
          </div>
        </main>
      </div>

      <ToastContainer toasts={toasts} onRemove={removeToast} />
    </div>
  );
}