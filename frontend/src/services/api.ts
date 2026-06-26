import axios from 'axios';
import { storage } from '../utils/storage';

const API_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use(async (config) => {
  const token = await storage.getItem('auth_token', null);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auth
export const authAPI = {
  register: (data: any) => api.post('/auth/register', data),
  login: (data: any) => api.post('/auth/login', data),
  getMe: () => api.get('/auth/me'),
};

// Opportunities
export const opportunitiesAPI = {
  getAll: (params?: any) => api.get('/opportunities', { params }),
  getById: (id: string) => api.get(`/opportunities/${id}`),
  update: (id: string, data: any) => api.patch(`/opportunities/${id}`, data),
};

// Parts
export const partsAPI = {
  getAll: (params?: any) => api.get('/parts', { params }),
  getById: (id: string) => api.get(`/parts/${id}`),
};

// Inquiries
export const inquiriesAPI = {
  create: (data: any) => api.post('/inquiries', data),
  getAll: (params?: any) => api.get('/inquiries', { params }),
  update: (id: string, status: string) => api.patch(`/inquiries/${id}`, null, { params: { status } }),
};

// Scraping
export const scrapingAPI = {
  trigger: () => api.post('/scraping/trigger'),
  getLogs: () => api.get('/scraping/logs'),
};

// Dashboard
export const dashboardAPI = {
  getStats: () => api.get('/stats/dashboard'),
};

export default api;
