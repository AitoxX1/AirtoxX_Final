import { apiGet, apiPost, apiPut, apiDelete } from './client';

export async function getAllUsers(token, params = {}) {
  const { page = 1, pageSize = 20, ...otherParams } = params;
  return apiGet('/api/auth/admin/users/', token, { page, page_size: pageSize, ...otherParams });
}

export async function createUser(token, userData) {
  return apiPost('/api/auth/admin/users/create/', token, userData);
}

export async function updateUser(token, userId, userData) {
  return apiPut(`/api/auth/admin/users/${userId}/`, token, userData);
}

export async function deleteUser(token, userId) {
  return apiDelete(`/api/auth/admin/users/${userId}/`, token);
}

export async function getSystemStats(token) {
  return apiGet('/api/auth/admin/stats/', token);
}

export async function getFacilityManagers(token, page = 1, pageSize = 20) {
  return apiGet('/api/auth/managers/', token, { page, page_size: pageSize });
}

export async function inviteFacilityManager(token, managerData) {
  return apiPost('/api/auth/managers/invite/', token, managerData);
}

export async function manageFacilityManager(token, managerId, action) {
  return apiPost(`/api/auth/managers/${managerId}/`, token, action);
}
