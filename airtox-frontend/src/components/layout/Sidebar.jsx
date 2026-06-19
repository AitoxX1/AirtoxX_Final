import {
  LayoutDashboard, ShieldAlert, Cpu, Bell, User, Settings,
  AlertTriangle, History, UserPlus, ShieldCheck, HelpCircle,
  Gavel, MapPin, LogOut, ChevronLeft, Megaphone, FileText, Shield,
  SlidersHorizontal, Gauge, Brain, Building2,
} from 'lucide-react';
import { Logo } from '../ui/Logo';
import { NAV_ITEMS } from '../../utils/permissions';

const ICON_MAP = {
  LayoutDashboard, ShieldAlert, Cpu, Bell, User, Settings,
  AlertTriangle, History, UserPlus, ShieldCheck, HelpCircle,
  Gavel, MapPin, LogOut, Megaphone, FileText, Shield,
  SlidersHorizontal, Gauge, Brain, Building2,
};

export default function Sidebar({ user, currentView, onNavigate, collapsed, onToggle, isDarkMode }) {
  const navItems = NAV_ITEMS[user?.role] || NAV_ITEMS.facility_manager;

  return (
    <div className={`${isDarkMode ? 'bg-slate-900 border-slate-700' : 'bg-white border-slate-100'} border-r flex flex-col transition-all duration-300 ${collapsed ? 'w-20' : 'w-64'} flex-shrink-0 h-full`}>
      <div className={`p-4 sm:p-5 border-b flex items-center justify-between ${isDarkMode ? 'border-slate-700' : 'border-slate-100'}`}>
        <Logo collapsed={collapsed} />
        <button onClick={onToggle} className={`${isDarkMode ? 'text-slate-400 hover:text-slate-200' : 'text-slate-400 hover:text-slate-600'} transition-colors p-1 lg:block hidden`}>
          <ChevronLeft size={18} className={`transition-transform ${collapsed ? 'rotate-180' : ''}`} />
        </button>
      </div>

      <nav className="flex-1 p-2 sm:p-3 space-y-1 overflow-y-auto">
        {navItems.map(item => {
          const IconComp = ICON_MAP[item.icon] || LayoutDashboard;
          const isActive = currentView === item.key;
          return (
            <button
              key={item.key}
              onClick={() => onNavigate(item.key)}
              className={`w-full flex items-center gap-3 px-3 sm:px-4 py-2.5 sm:py-3 rounded-xl text-xs sm:text-sm font-bold transition-all duration-200 ${
                isActive
                  ? `${isDarkMode ? 'bg-emerald-900/20 text-emerald-400' : 'bg-emerald-50 text-emerald-600'} shadow-sm`
                  : `${isDarkMode ? 'text-slate-300 hover:bg-slate-800 hover:text-slate-100' : 'text-slate-500 hover:bg-slate-50 hover:text-slate-700'}`
              }`}
            >
              <IconComp size={18} className={isActive ? (isDarkMode ? 'text-emerald-400' : 'text-emerald-500') : (isDarkMode ? 'text-slate-400' : 'text-slate-400')} />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </button>
          );
        })}
      </nav>

      <div className={`p-2 sm:p-3 border-t ${isDarkMode ? 'border-slate-700' : 'border-slate-100'}`}>
        <div className={`flex items-center gap-2 sm:gap-3 px-2 sm:px-4 py-2 sm:py-3 ${collapsed ? 'justify-center' : ''}`}>
          <div className="w-8 h-8 sm:w-9 sm:h-9 bg-gradient-to-br from-emerald-400 to-emerald-600 rounded-xl flex items-center justify-center text-white text-xs font-black flex-shrink-0">
            {user?.first_name?.[0] || user?.email?.[0] || 'U'}
          </div>
          {!collapsed && (
            <div className="flex-1 min-w-0">
              <p className={`text-xs sm:text-sm font-bold ${isDarkMode ? 'text-slate-100' : 'text-slate-800'} truncate`}>
                {user?.first_name ? `${user.first_name} ${user.last_name || ''}` : user?.email || 'User'}
              </p>
              <p className={`text-[10px] ${isDarkMode ? 'text-slate-400' : 'text-slate-400'} font-semibold uppercase tracking-wider truncate`}>
                {user?.role?.replace('_', ' ') || 'N/A'}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}