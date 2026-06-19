import { apiGet, apiPost, apiPut, apiDelete } from './client';

export async function getViolations(token, facilityId = null, userRole = null, page = 1, pageSize = 20) {
  const params = { page, page_size: pageSize };
  if (facilityId) params.facility_id = facilityId;
  return apiGet('/api/enforcement/violations/', token, params);
}

export async function createViolation(token, violationData) {
  return apiPost('/api/enforcement/violations/create/', token, violationData);
}

export async function getViolationDetail(token, violationId) {
  return apiGet(`/api/enforcement/violations/${violationId}/`, token);
}

export async function updateViolation(token, violationId, data) {
  return apiPut(`/api/enforcement/violations/${violationId}/update/`, token, data);
}

export async function deleteViolation(token, violationId) {
  return apiDelete(`/api/enforcement/violations/${violationId}/delete/`, token);
}

export async function approveViolation(token, violationId, notes = '') {
  return apiPost(`/api/enforcement/violations/${violationId}/approve/`, token, { notes });
}

export async function rejectViolation(token, violationId, reason = '') {
  return apiPost(`/api/enforcement/violations/${violationId}/reject/`, token, { reason });
}

export async function markViolationPaid(token, violationId, paymentReference = '') {
  return apiPost(`/api/enforcement/violations/${violationId}/mark-paid/`, token, { payment_reference: paymentReference });
}

export async function getOverdueViolations(token) {
  return apiGet('/api/enforcement/violations/overdue/', token);
}

export async function calculateFinePreview(token, data) {
  return apiPost('/api/enforcement/config/fine-calculator/', token, data);
}

export async function getViolationStatistics(token) {
  return apiGet('/api/enforcement/statistics/violations/', token);
}

export async function getViolationTimeline(token, violationId) {
  return apiGet(`/api/enforcement/violations/${violationId}/timeline/`, token);
}

export async function getAppealTimeline(token, appealId) {
  return apiGet(`/api/enforcement/appeals/${appealId}/timeline/`, token);
}

export async function getEnforcementSummary(token) {
  return apiGet('/api/enforcement/statistics/enforcement/', token);
}

export async function getAlerts(token, minutes = 60) {
  return apiGet('/api/enforcement/alerts/', token, { minutes });
}

export async function getZoneComplianceSummary(token) {
  return apiGet('/api/enforcement/zones/compliance-summary/', token);
}

export async function getRegulatoryReport(token, filters = {}) {
  return apiGet('/api/enforcement/reports/regulatory/', token, filters);
}

export async function exportViolationsCSV(token, filters = {}) {
  return apiGet('/api/enforcement/reports/export-csv/', token, filters);
}

export async function createAppeal(token, appealData) {
  return apiPost('/api/enforcement/appeals/create/', token, appealData);
}

export async function getAppeals(token, page = 1, pageSize = 20) {
  return apiGet('/api/enforcement/appeals/', token, { page, page_size: pageSize });
}

export async function getAppealDetail(token, appealId) {
  return apiGet(`/api/enforcement/appeals/${appealId}/`, token);
}

export async function approveAppeal(token, appealId, decisionReason = '', reviewNotes = '') {
  return apiPost(`/api/enforcement/appeals/${appealId}/approve/`, token, { decision_reason: decisionReason, review_notes: reviewNotes });
}

export async function rejectAppeal(token, appealId, decisionReason = '', reviewNotes = '') {
  return apiPost(`/api/enforcement/appeals/${appealId}/reject/`, token, { decision_reason: decisionReason, review_notes: reviewNotes });
}

export async function getEnforcementActions(token, params = {}) {
  return apiGet('/api/enforcement/enforcement-actions/', token, params);
}

export async function createEnforcementAction(token, actionData) {
  return apiPost('/api/enforcement/enforcement-actions/create/', token, actionData);
}

// Fine Configuration Management
export async function getFineConfiguration(token) {
  return apiGet('/api/enforcement/config/fines/', token);
}

export async function updateFineConfiguration(token, violationType, penaltyAmount) {
  return apiPut('/api/enforcement/config/fines/update/', token, {
    violation_type: violationType,
    penalty_amount: penaltyAmount
  });
}

export async function bulkUpdateFines(token, updates) {
  return apiPost('/api/enforcement/config/fines/bulk-update/', token, { updates });
}

// Email Configuration

export async function getEmailConfig(token) {
  return apiGet('/api/enforcement/config/email/', token);
}

export async function updateEmailConfig(token, configData) {
  return apiPut('/api/enforcement/config/email/update/', token, configData);
}

export async function testEmailConfig(token) {
  return apiPost('/api/enforcement/config/email/test/', token, {});
}
