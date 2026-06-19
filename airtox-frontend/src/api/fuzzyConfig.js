import { apiGet, apiPut } from './client';

export async function getFuzzyConfig(token) {
  return apiGet('/api/ml/fuzzy-config/', token);
}

export async function updateFuzzyConfig(token, configData) {
  return apiPut('/api/ml/fuzzy-config/', token, configData);
}
