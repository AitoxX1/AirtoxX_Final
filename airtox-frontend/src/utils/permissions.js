import { Shield } from 'lucide-react';

export const ROLE_PERMISSIONS = {
  super_admin: {
    canCreateUsers: true,
    canViewAllOrganizations: true,
    canViewAllFacilities: true,
    canCreateViolations: true,
    canManageFines: true,
    canViewHistoricalData: true,
    canEditData: true,
    canViewSystemStats: true,
    canViewViolations: true,
    canViewAlerts: true,
    canViewAIForecast: true,
    maxHistoricalDays: null
  },
  epa_authority: {
    canCreateUsers: false,
    canViewAllOrganizations: true,
    canViewAllFacilities: true,
    canCreateViolations: true,
    canManageFines: true,
    canViewHistoricalData: true,
    canEditData: true,
    canViewSystemStats: true,
    canViewViolations: true,
    canViewAlerts: true,
    canViewAIForecast: true,
    maxHistoricalDays: null
  },
  enforcement_officer: {
    canCreateUsers: false,
    canViewAllOrganizations: true,
    canViewAllFacilities: true,
    canCreateViolations: true,
    canManageFines: false,
    canViewHistoricalData: true,
    canEditData: true,
    canViewSystemStats: false,
    canViewViolations: true,
    canViewAlerts: true,
    canViewAIForecast: true,
    maxHistoricalDays: null // unlimited
  },
  facility_owner: {
    canCreateUsers: true,
    canViewAllOrganizations: false,
    canViewAllFacilities: false,
    canCreateViolations: false,
    canManageFines: false,
    canViewHistoricalData: true,
    canEditData: false,
    canViewSystemStats: false,
    canViewViolations: true,
    canViewAlerts: true,
    canViewAIForecast: true,
    maxHistoricalDays: 365
  },
  facility_manager: {
    canCreateUsers: false,
    canViewAllOrganizations: false,
    canViewAllFacilities: false,
    canCreateViolations: false,
    canManageFines: false,
    canViewHistoricalData: true,
    canEditData: false,
    canViewSystemStats: false,
    canViewViolations: true,
    canViewAlerts: true,
    canViewAIForecast: true,
    maxHistoricalDays: 30
  }
};

export function hasPermission(userRole, permission) {
  if (!userRole || !ROLE_PERMISSIONS[userRole]) return false;
  return ROLE_PERMISSIONS[userRole][permission] || false;
}

export function getRolePermissions(userRole) {
  return ROLE_PERMISSIONS[userRole] || ROLE_PERMISSIONS.facility_manager;
}

export const NAV_ITEMS = {
  super_admin: [
    // { key: 'dashboard', icon: 'LayoutDashboard', label: 'Live Overview' },
    { key: 'admin-dashboard', icon: 'ShieldCheck', label: 'Admin Dashboard' },
    { key: 'users', icon: 'UserPlus', label: 'User Management' },
    { key: 'organizations', icon: 'ShieldCheck', label: 'Organizations' },
    // { key: 'zones', icon: 'MapPin', label: 'Zones' },
    { key: 'permissions', icon: 'Shield', label: 'Role Permissions' },
    { key: 'aqi-breakpoints', icon: 'SlidersHorizontal', label: 'AQI Breakpoints' },
    { key: 'peqs-thresholds', icon: 'Gauge', label: 'PEQS Thresholds' },
    { key: 'fuzzy-config', icon: 'Brain', label: 'Fuzzy AQI Config' },
    { key: 'appeals', icon: 'FileText', label: 'Appeal Management' },
    { key: 'enforcement', icon: 'LayoutDashboard', label: 'Enforcement Dashboard' },
    { key: 'violations', icon: 'ShieldAlert', label: 'Violations' },
    { key: 'fines', icon: 'Gavel', label: 'Fine Management' },
    { key: 'regulatory', icon: 'ShieldCheck', label: 'Regulatory Reports' },
    // { key: 'alerts', icon: 'Megaphone', label: 'Zone Alerts' },
    { key: 'sensors', icon: 'Cpu', label: 'Sensor Network' },
    // { key: 'historical', icon: 'History', label: 'Historical Data' },
    { key: 'profile', icon: 'User', label: 'My Identity' },
    { key: 'settings', icon: 'Settings', label: 'Settings' },
    { key: 'help', icon: 'HelpCircle', label: 'Help & FAQ' },
  ],
  epa_authority: [
    // { key: 'dashboard', icon: 'LayoutDashboard', label: 'Live Overview' },
    { key: 'epa-dashboard', icon: 'Building2', label: 'EPA Dashboard' },
    { key: 'organizations', icon: 'ShieldCheck', label: 'Organizations' },
    { key: 'enforcement', icon: 'LayoutDashboard', label: 'Enforcement Dashboard' },
    { key: 'violations', icon: 'ShieldAlert', label: 'Violations' },
    { key: 'appeals', icon: 'FileText', label: 'Appeal Management' },
    { key: 'fines', icon: 'Gavel', label: 'Fine Management' },
    { key: 'aqi-breakpoints', icon: 'SlidersHorizontal', label: 'AQI Breakpoints' },
    { key: 'peqs-thresholds', icon: 'Gauge', label: 'PEQS Thresholds' },
    { key: 'fuzzy-config', icon: 'Brain', label: 'Fuzzy AQI Config' },
    { key: 'regulatory', icon: 'ShieldCheck', label: 'Regulatory Reports' },
    // { key: 'alerts', icon: 'Megaphone', label: 'Zone Alerts' },
    { key: 'sensors', icon: 'Cpu', label: 'Sensor Network' },
    // { key: 'historical', icon: 'History', label: 'Historical Data' },
    { key: 'profile', icon: 'User', label: 'My Identity' },
    { key: 'settings', icon: 'Settings', label: 'Settings' },
    { key: 'help', icon: 'HelpCircle', label: 'Help & FAQ' },
  ],
  enforcement_officer: [
    // { key: 'dashboard', icon: 'LayoutDashboard', label: 'Live Overview' },
    { key: 'enforcement', icon: 'LayoutDashboard', label: 'Enforcement Dashboard' },
    { key: 'violations', icon: 'ShieldAlert', label: 'Violations' },
    { key: 'appeals', icon: 'FileText', label: 'Appeal Management' },
    // { key: 'alerts', icon: 'Megaphone', label: 'Zone Alerts' },
    { key: 'sensors', icon: 'Cpu', label: 'Sensor Network' },
    // { key: 'historical', icon: 'History', label: 'Historical Data' },
    { key: 'profile', icon: 'User', label: 'My Identity' },
    { key: 'settings', icon: 'Settings', label: 'Settings' },
    { key: 'help', icon: 'HelpCircle', label: 'Help & FAQ' },
  ],
  facility_owner: [
    { key: 'owner-dashboard', icon: 'LayoutDashboard', label: 'My Facility' },
    { key: 'violations', icon: 'ShieldAlert', label: 'My Violations' },
    { key: 'my-appeals', icon: 'FileText', label: 'My Appeals' },
    { key: 'historical', icon: 'History', label: 'Historical Data' },
    { key: 'managers', icon: 'UserPlus', label: 'Facility Managers' },
    // { key: 'alerts', icon: 'Megaphone', label: 'Zone Alerts' },
    { key: 'sensors', icon: 'Cpu', label: 'Sensor Network' },
    { key: 'profile', icon: 'User', label: 'My Identity' },
    { key: 'settings', icon: 'Settings', label: 'Settings' },
    { key: 'help', icon: 'HelpCircle', label: 'Help & FAQ' },
  ],
  facility_manager: [
    { key: 'dashboard', icon: 'LayoutDashboard', label: 'Dashboard' },
    { key: 'violations', icon: 'ShieldAlert', label: 'Violations' },
    { key: 'my-appeals', icon: 'FileText', label: 'My Appeals' },
    { key: 'historical', icon: 'History', label: 'Historical Data' },
    // { key: 'alerts', icon: 'Megaphone', label: 'Zone Alerts' },
    { key: 'sensors', icon: 'Cpu', label: 'Sensor Network' },
    { key: 'profile', icon: 'User', label: 'My Identity' },
    { key: 'settings', icon: 'Settings', label: 'Settings' },
    { key: 'help', icon: 'HelpCircle', label: 'Help & FAQ' },
  ]
};
