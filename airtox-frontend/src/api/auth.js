import { apiPost, apiGet, apiPut } from './client';

export async function login(email, password, role = 'facility_manager') {
  return apiPost('/api/auth/login/', null, { email, password, role });
}

export async function register(email, password, role, orgData) {
  return apiPost('/api/auth/register/', null, { email, password, role, ...orgData });
}

export async function getProfile(token) {
  return apiGet('/api/auth/profile/', token);
}

export async function updateProfile(token, profileData) {
  return apiPut('/api/auth/profile/update/', token, profileData);
}

export async function changePassword(token, oldPassword, newPassword, confirmPassword) {
  return apiPost('/api/auth/profile/change-password/', token, {
    old_password: oldPassword,
    new_password: newPassword,
    confirm_password: confirmPassword,
  });
}

export async function getOrganizationUsers(token) {
  return apiGet('/api/auth/organization/users/', token);
}

export async function getUserSessions(token) {
  return apiGet('/api/auth/sessions/', token);
}

export async function logout(token) {
  return apiPost('/api/auth/logout/', token);
}
