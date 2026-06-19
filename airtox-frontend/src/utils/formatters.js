export function formatCurrency(amount) {
  if (amount === null || amount === undefined) return 'PKR 0';
  return `PKR ${Number(amount).toLocaleString()}`;
}

export function formatDate(dateStr) {
  if (!dateStr) return 'N/A';
  try {
    return new Date(dateStr).toLocaleDateString();
  } catch {
    return dateStr;
  }
}

export function formatDateTime(dateStr) {
  if (!dateStr) return 'N/A';
  try {
    return new Date(dateStr).toLocaleString();
  } catch {
    return dateStr;
  }
}

export function truncateId(id) {
  if (!id) return '';
  return id.length > 8 ? id.slice(0, 8) + '...' : id;
}

export function capitalize(str) {
  if (!str) return '';
  return str.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}
