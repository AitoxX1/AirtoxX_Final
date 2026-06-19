import { apiGet, apiPost, apiPut, apiDelete } from './client';

export async function getAllOrganizations(token, page = 1, pageSize = 20) {
  return apiGet('/api/auth/admin/organizations/', token, { page, page_size: pageSize });
}

export async function createOrganization(token, orgData) {
  return apiPost('/api/auth/admin/organizations/create/', token, orgData);
}

export async function updateOrganization(token, orgId, orgData) {
  return apiPut(`/api/auth/admin/organizations/${orgId}/`, token, orgData);
}

export async function deleteOrganization(token, orgId) {
  return apiDelete(`/api/auth/admin/organizations/${orgId}/`, token);
}
