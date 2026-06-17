/**
 * DocuChat AI — API Client
 * Axios instance with JWT interceptors.
 */
import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// ─── Request interceptor: attach JWT token ───
api.interceptors.request.use(
  (config) => {
    if (typeof window !== 'undefined') {
      const token = localStorage.getItem('access_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ─── Response interceptor: auto-refresh expired tokens ───
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const refreshToken = localStorage.getItem('refresh_token');
        if (!refreshToken) {
          throw new Error('No refresh token');
        }

        const response = await axios.post(`${API_URL}/api/auth/refresh/`, {
          refresh: refreshToken,
        });

        const { access } = response.data;
        localStorage.setItem('access_token', access);

        originalRequest.headers.Authorization = `Bearer ${access}`;
        return api(originalRequest);
      } catch (refreshError) {
        // Refresh failed — clear tokens and redirect to login
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        if (typeof window !== 'undefined') {
          window.location.href = '/login';
        }
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export default api;

// ─── Auth API ───
export const authAPI = {
  register: (data: { email: string; full_name: string; password: string; password_confirm: string }) =>
    axios.post(`${API_URL}/api/auth/register/`, data),

  login: (data: { email: string; password: string }) =>
    axios.post(`${API_URL}/api/auth/login/`, data),

  getProfile: () =>
    api.get('/auth/profile/'),
};

// ─── Documents API ───
export const documentsAPI = {
  list: () =>
    api.get('/documents/'),

  get: (id: string) =>
    api.get(`/documents/${id}/`),

  upload: (file: File, title?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    if (title) formData.append('title', title);
    return api.post('/documents/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  delete: (id: string) =>
    api.delete(`/documents/${id}/`),

  retry: (id: string) =>
    api.post(`/documents/${id}/retry/`),
};

// ─── Chat API ───
export const chatAPI = {
  listSessions: (documentId?: string) =>
    api.get('/chat/sessions/', { params: documentId ? { document_id: documentId } : {} }),

  getSession: (id: string) =>
    api.get(`/chat/sessions/${id}/`),

  deleteSession: (id: string) =>
    api.delete(`/chat/sessions/${id}/`),

  createMultiDocSession: (documentIds: string[], title?: string) =>
    api.post('/chat/sessions/', { document_ids: documentIds, title: title || `Chat with ${documentIds.length} documents` }),

  // SSE streaming handled separately
  streamUrl: (documentId: string) =>
    `${API_URL}/api/chat/${documentId}/stream/`,
};

// ─── PDF Tools API ───
export const pdfToolsAPI = {
  listOperations: () =>
    api.get('/pdf-tools/operations/'),

  merge: (documentIds: string[]) =>
    api.post('/pdf-tools/merge/', { document_ids: documentIds }),

  split: (documentId: string, pageRanges: string) =>
    api.post(`/pdf-tools/${documentId}/split/`, { page_ranges: pageRanges }),

  compress: (documentId: string, quality: string = 'medium') =>
    api.post(`/pdf-tools/${documentId}/compress/`, { quality }),

  ocr: (documentId: string) =>
    api.post(`/pdf-tools/${documentId}/ocr/`),

  summarize: (documentId: string) =>
    api.post(`/pdf-tools/${documentId}/summarize/`),

  downloadUrl: (operationId: string) =>
    `${API_URL}/api/pdf-tools/operations/${operationId}/download/`,
};
