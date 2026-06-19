import { apiGet, apiPut, apiPost } from './client';

// Get all available permissions (for UI display)
export async function getAllPermissions(token) {
  return apiGet('/api/accounts/admin/permissions/', token);
}

// Get permissions for all roles
export async function getRolePermissions(token) {
  return apiGet('/api/accounts/admin/permissions/roles/', token);
}

// Get permissions for a specific role
export async function getRolePermissionDetail(token, role) {
  return apiGet(`/api/accounts/admin/permissions/roles/${role}/`, token);
}

// Update permissions for a role
export async function updateRolePermissions(token, role, data) {
  return apiPut(`/api/accounts/admin/permissions/roles/${role}/update/`, token, data);
}

// Get permission audit logs
export async function getPermissionAuditLogs(token, page = 1, pageSize = 20) {
  return apiGet('/api/accounts/admin/permissions/audit/', token, { page, page_size: pageSize });
}

// Seed default permissions
export async function seedPermissions(token) {
  return apiPost('/api/accounts/admin/permissions/seed/', token, {});
}
