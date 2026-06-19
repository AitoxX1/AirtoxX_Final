import { apiGet, apiPost, apiPut, apiDelete } from './client';

export async function getTelemetryData(token, params = {}) {
  const { facilityId = null, userRole = null, page = 1, pageSize = 20, ...otherParams } = params;
  const queryParams = { page, page_size: pageSize };
  if (facilityId) queryParams.facility_id = facilityId;
  Object.assign(queryParams, otherParams);
  return apiGet('/api/telemetry/', token, queryParams);
}

export async function getDashboardStats(token) {
  return apiGet('/api/telemetry/dashboard/', token);
}

export async function detectAnomaly(token, sensorData) {
  return apiPost('/api/ml/anomaly/', token, sensorData);
}

export async function predictAQI(token, sensorData) {
  return apiPost('/api/ml/predict/', token, sensorData);
}

export async function predictAQIFuzzy(token, sensorData) {
  return apiPost('/api/ml/fuzzy-predict/', token, sensorData);
}

export async function predictAQIXGBoost(token, sensorData) {
  return apiPost('/api/ml/predict-xgb/', token, sensorData);
}

export async function trainXGBoostModel(token) {
  return apiPost('/api/ml/train/', token, { model_type: 'aqi_prediction' });
}

export async function getEPASummary(token) {
  return apiGet('/api/ml/epa-summary/', token);
}

export async function getEPAPredictions(token) {
  return apiGet('/api/ml/epa-predictions/', token);
}

// Device management functions
export async function registerSensorDevice(token, deviceData) {
  return apiPost('/api/telemetry/devices/register/', token, deviceData);
}

export async function autoRegisterDevice(deviceData) {
  // No authentication required for auto-registration
  const token = null;
  return apiPost('/api/telemetry/devices/auto-register/', token, deviceData);
}

export async function assignDeviceToFacility(token, deviceId, assignmentData) {
  return apiPost(`/api/telemetry/devices/${deviceId}/assign/`, token, assignmentData);
}

export async function getSensorDevices(token, params = {}) {
  const { page = 1, pageSize = 20, ...otherParams } = params;
  return apiGet('/api/telemetry/devices/', token, { page, page_size: pageSize, ...otherParams });
}

export async function getOnlineUnassignedDevices(token) {
  return apiGet('/api/telemetry/devices/online-unassigned/', token);
}

export async function updateSensorDevice(token, deviceId, updateData) {
  return apiPut(`/api/telemetry/devices/${deviceId}/`, token, updateData);
}

export async function deleteSensorDevice(token, deviceId) {
  return apiDelete(`/api/telemetry/devices/${deviceId}/`, token);
}