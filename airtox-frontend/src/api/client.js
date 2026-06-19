// Smart API Base URL - Auto-detect protocol and force HTTPS when needed
const ENV_API_BASE = process.env.REACT_APP_API_BASE_URL;

// Detect if frontend is running on HTTPS
const isHTTPS = typeof window !== 'undefined' && window.location.protocol === 'https:';

// If env var is set, use it but force HTTPS protocol if page is HTTPS
let API_BASE;
if (ENV_API_BASE) {
  // Replace http:// with https:// if page is loaded via HTTPS
  API_BASE = isHTTPS ? ENV_API_BASE.replace(/^http:\/\//, 'https://') : ENV_API_BASE;
} else {
  // Fallback: use HTTPS if page is HTTPS, otherwise localhost
  API_BASE = isHTTPS 
    ? 'https://mobile.xn--mgbaunf8hlu60j.com' 
    : 'http://localhost:8000';
}

console.log('[API Client] Page Protocol:', window.location.protocol);
console.log('[API Client] Using API_BASE:', API_BASE);

function getToken() {
  return localStorage.getItem('authToken');
}

export async function apiRequest(endpoint, options = {}) {
  const token = options.token || getToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    ...options.headers,
  };

  // Double-check: Force HTTPS if page is HTTPS
  let requestUrl = `${API_BASE}${endpoint}`;
  const isPageHTTPS = typeof window !== 'undefined' && window.location.protocol === 'https:';
  if (isPageHTTPS && requestUrl.startsWith('http://')) {
    requestUrl = requestUrl.replace('http://', 'https://');
    console.warn('[API] Forced HTTP -> HTTPS for:', requestUrl);
  }

  console.log('[API Request]', requestUrl);

  const response = await fetch(requestUrl, {
    ...options,
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    const message = errorData.message || errorData.detail || errorData.error || `Request failed: ${response.status}`;
    throw new Error(message);
  }

  if (response.status === 204) return true;
  return response.json();
}

export async function apiGet(endpoint, token, params = {}) {
  const searchParams = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== null && value !== undefined) searchParams.append(key, value);
  });
  const query = searchParams.toString();
  const url = query ? `${endpoint}?${query}` : endpoint;
  return apiRequest(url, { token, method: 'GET' });
}

export async function apiPost(endpoint, token, body) {
  return apiRequest(endpoint, { token, method: 'POST', body });
}

export async function apiPut(endpoint, token, body) {
  return apiRequest(endpoint, { token, method: 'PUT', body });
}

export async function apiDelete(endpoint, token) {
  return apiRequest(endpoint, { token, method: 'DELETE' });
}

export default API_BASE;
