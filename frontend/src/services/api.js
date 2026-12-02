import axios from 'axios';

const baseURL = import.meta.env.VITE_API_BASE_URL?.trim() || '';

const api = axios.create({
  baseURL,
  timeout: 75000,
  headers: {
    'Content-Type': 'application/json',
  },
});

let unauthorizedHandler = null;

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = typeof handler === 'function' ? handler : null;
}

api.interceptors.response.use(
  (response) => {
    const contentType = response?.headers?.['content-type'] || '';
    if (
      typeof response?.data === 'string' &&
      contentType.includes('text/html')
    ) {
      return Promise.reject(
        new Error(
          'Received an HTML page instead of an API JSON response. Verify the backend server is running.'
        )
      );
    }
    return response;
  },
  (error) => {
    const status = error?.response?.status;
    const requestUrl = String(error?.config?.url || '');
    const isAuthAttempt =
      requestUrl.includes('/api/auth/login') || requestUrl.includes('/api/auth/register');
    if (status === 401 && !isAuthAttempt && unauthorizedHandler) {
      unauthorizedHandler();
    }
    return Promise.reject(error);
  }
);

/**
 * Store or clear the Bearer JWT in Axios in-memory defaults.
 * Tokens are kept in React/JS memory rather than localStorage/sessionStorage.
 */
export function setAuthToken(token) {
  if (token) {
    api.defaults.headers.common.Authorization = `Bearer ${token}`;
  } else {
    delete api.defaults.headers.common.Authorization;
  }
}

export function extractApiError(err, fallback = 'An unexpected error occurred.') {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string' && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((item) => item?.msg || String(item)).join(' ');
  }
  if (err?.code === 'ECONNABORTED') {
    return 'The request timed out while waiting for the server. If the backend is waking up from sleep, please try again in a few seconds.';
  }
  if (err?.message) {
    return err.message;
  }
  return fallback;
}

export async function registerUser({ name, email, password }) {
  const response = await api.post('/api/auth/register', {
    name,
    email,
    password,
  });
  return response.data;
}

export async function loginUser({ email, password }) {
  const response = await api.post('/api/auth/login', {
    email,
    password,
  });
  return response.data;
}

export async function fetchCurrentUser() {
  const response = await api.get('/api/auth/me');
  return response.data;
}

export async function deleteCurrentAccount() {
  await api.delete('/api/auth/me');
}

export async function fetchDashboard() {
  const response = await api.get('/api/dashboard');
  return response.data;
}

export async function createInvestigation({ claim, category, signal } = {}) {
  const response = await api.post(
    '/api/investigations',
    {
      claim,
      category: category || null,
    },
    { timeout: 90000, signal }
  );
  return response.data;
}

export async function listInvestigations({ q = '', assessment = '', page = 1, pageSize = 10 } = {}) {
  const params = { page, page_size: pageSize };
  if (q.trim()) {
    params.q = q.trim();
  }
  if (assessment && assessment !== 'all') {
    params.assessment = assessment;
  }
  const response = await api.get('/api/investigations', { params });
  return response.data;
}

export async function getInvestigation(id) {
  const response = await api.get(`/api/investigations/${id}`);
  return response.data;
}

export async function deleteInvestigation(id) {
  await api.delete(`/api/investigations/${id}`);
}

export async function previewSearchSources({ query, category, maxResults = 7, signal } = {}) {
  const response = await api.post(
    '/api/search',
    {
      query, category: category || null,
      max_results: maxResults,
    },
    { signal }
  );
  return response.data;
}
