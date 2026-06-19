export function getAqiColor(aqi) {
  if (aqi <= 50) return { text: 'text-emerald-600', bg: 'bg-emerald-50', border: 'border-emerald-200', label: 'Good', dot: 'bg-emerald-500' };
  if (aqi <= 100) return { text: 'text-yellow-600', bg: 'bg-yellow-50', border: 'border-yellow-200', label: 'Moderate', dot: 'bg-yellow-500' };
  if (aqi <= 150) return { text: 'text-orange-600', bg: 'bg-orange-50', border: 'border-orange-200', label: 'Unhealthy', dot: 'bg-orange-500' };
  if (aqi <= 200) return { text: 'text-red-600', bg: 'bg-red-50', border: 'border-red-200', label: 'Unhealthy', dot: 'bg-red-500' };
  return { text: 'text-purple-600', bg: 'bg-purple-50', border: 'border-purple-200', label: 'Hazardous', dot: 'bg-purple-500' };
}

export function getSeverityStyle(level) {
  if (!level) return 'bg-yellow-100 text-yellow-700 border border-yellow-200';
  const l = level.toLowerCase();
  if (l === 'critical') return 'bg-red-100 text-red-700 border border-red-200';
  if (l === 'major' || l === 'high') return 'bg-orange-100 text-orange-700 border border-orange-200';
  if (l === 'moderate') return 'bg-amber-100 text-amber-700 border border-amber-200';
  return 'bg-yellow-100 text-yellow-700 border border-yellow-200';
}

export function getStatusStyle(status) {
  if (!status) return 'bg-slate-50 text-slate-600';
  const s = status.toLowerCase();
  if (s === 'open') return 'bg-red-50 text-red-600';
  if (s === 'under_review') return 'bg-blue-50 text-blue-600';
  if (s === 'appealed') return 'bg-purple-50 text-purple-600';
  if (s === 'resolved' || s === 'closed') return 'bg-emerald-50 text-emerald-600';
  if (s === 'fine_issued') return 'bg-amber-50 text-amber-600';
  if (s === 'escalated' || s === 'dismissed') return 'bg-red-50 text-red-600';
  return 'bg-slate-50 text-slate-600';
}

export const FONT_SIZE_MAP = {
  small: { base: 'text-xs', h1: 'text-lg', h2: 'text-base' },
  medium: { base: 'text-sm', h1: 'text-2xl', h2: 'text-xl' },
  large: { base: 'text-base', h1: 'text-3xl', h2: 'text-2xl' },
};
