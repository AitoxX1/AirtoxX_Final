import { apiGet, apiPost, apiPut, apiDelete } from './client';

export async function getFacilities(token, page = 1, pageSize = 20) {
  return apiGet('/api/facilities/', token, { page, page_size: pageSize });
}

export async function createFacility(token, facilityData) {
  return apiPost('/api/facilities/', token, facilityData);
}

export async function updateFacility(token, facilityId, data) {
  return apiPut(`/api/facilities/${facilityId}/`, token, data);
}

export async function deleteFacility(token, facilityId) {
  return apiDelete(`/api/facilities/${facilityId}/`, token);
}

export async function getZones(token, page = 1, pageSize = 20) {
  return apiGet('/api/facilities/zones/', token, { page, page_size: pageSize });
}

export async function createZone(token, zoneData) {
  return apiPost('/api/facilities/zones/', token, zoneData);
}

export async function updateZone(token, zoneId, zoneData) {
  return apiPut(`/api/facilities/zones/${zoneId}/`, token, zoneData);
}

export async function deleteZone(token, zoneId) {
  return apiDelete(`/api/facilities/zones/${zoneId}/`, token);
}

// IQAir API proxy functions
export async function getIQAirStates(token, country = 'Pakistan') {
  return apiGet('/api/facilities/iqair/states/', token, { country });
}

export async function getIQAirCities(token, country = 'Pakistan', state) {
  // IQAir API requires state — use getIQAirStates() first, then call this with the selected state
  const params = { country, state };
  return apiGet('/api/facilities/iqair/cities/', token, params);
}

export async function getIQAirCityData(token, city, state, country = 'Pakistan') {
  return apiGet('/api/facilities/iqair/city-data/', token, { city, state, country });
}

export async function getIQAirNearest(token, lat, lon) {
  return apiGet('/api/facilities/iqair/nearest/', token, { lat, lon });
}
