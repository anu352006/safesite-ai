import axios from 'axios';

// Get API base URL from Vite environment variable or default to relative '/api'
const rawApiUrl = import.meta.env.VITE_API_BASE_URL || '/api';
const baseURL = rawApiUrl.endsWith('/') ? rawApiUrl.slice(0, -1) : rawApiUrl;

const api = axios.create({
  baseURL,
  timeout: 60000,
});

// Helper to determine the backend origin host (without trailing /api)
export const getBackendHost = () => {
  if (import.meta.env.VITE_API_BASE_URL) {
    return import.meta.env.VITE_API_BASE_URL.replace(/\/api\/?$/, '').replace(/\/$/, '');
  }
  return '';
};

// Helper to resolve static media URLs (processed videos, evidence snapshots) in both local and cloud deployments
export const getMediaUrl = (relativePath) => {
  if (!relativePath) return '';
  if (relativePath.startsWith('http://') || relativePath.startsWith('https://') || relativePath.startsWith('data:')) {
    return relativePath;
  }
  const host = getBackendHost();
  const cleanPath = relativePath.startsWith('/') ? relativePath : `/${relativePath}`;
  return `${host}${cleanPath}`;
};

export const getVideoDownloadUrl = (videoId) => {
  const host = getBackendHost();
  return `${host}/api/videos/${videoId}/download`;
};

export const getDashboardStats = async () => {
  const res = await api.get('/stats/dashboard');
  return res.data;
};

export const getAnalyticsData = async () => {
  const res = await api.get('/stats/analytics');
  return res.data;
};

// Restricted & Danger Zones
export const getZones = async () => {
  const res = await api.get('/zones');
  return res.data;
};

export const createZone = async (zoneData) => {
  const res = await api.post('/zones', zoneData);
  return res.data;
};

export const updateZone = async (id, zoneData) => {
  const res = await api.put(`/zones/${id}`, zoneData);
  return res.data;
};

export const deleteZone = async (id) => {
  const res = await api.delete(`/zones/${id}`);
  return res.data;
};

export const getZoneEvents = async (params = {}) => {
  const res = await api.get('/zones/events', { params });
  return res.data;
};

// AI Human Detection
export const detectImage = async (formData) => {
  const res = await api.post('/detection/image', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return res.data;
};

export const detectFrame = async (formData) => {
  const res = await api.post('/detection/frame', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return res.data;
};

// Videos
export const uploadVideo = async (formData, onUploadProgress) => {
  const res = await api.post('/videos/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress,
  });
  return res.data;
};

export const getVideos = async () => {
  const res = await api.get('/videos');
  return res.data;
};

export const getVideo = async (id) => {
  const res = await api.get(`/videos/${id}`);
  return res.data;
};

export const deleteVideo = async (id) => {
  const res = await api.delete(`/videos/${id}`);
  return res.data;
};

// Webcam
export const startServerWebcam = async (cameraIndex = 0) => {
  const res = await api.post(`/webcam/start?camera_index=${cameraIndex}`);
  return res.data;
};

export const stopServerWebcam = async () => {
  const res = await api.post('/webcam/stop');
  return res.data;
};

export const getServerWebcamStatus = async () => {
  const res = await api.get('/webcam/status');
  return res.data;
};

// Unified Safety Alerts
export const getAlerts = async (params = {}) => {
  const res = await api.get('/alerts', { params });
  return res.data;
};

export const getAlertsSummary = async () => {
  const res = await api.get('/alerts/summary');
  return res.data;
};

export const acknowledgeAlert = async (id) => {
  const res = await api.post(`/alerts/${id}/acknowledge`);
  return res.data;
};

export const resolveAlert = async (id, data = { resolved_by: 'Safety Supervisor', notes: '' }) => {
  const res = await api.post(`/alerts/${id}/resolve`, data);
  return res.data;
};

export const deleteAlert = async (id) => {
  const res = await api.delete(`/alerts/${id}`);
  return res.data;
};

// PPE Monitoring
export const getPPEViolations = async (params = {}) => {
  const res = await api.get('/ppe/violations', { params });
  return res.data;
};

export const getPPEComplianceStats = async () => {
  const res = await api.get('/ppe/compliance-stats');
  return res.data;
};

export const detectPPEImage = async (formData) => {
  const res = await api.post('/ppe/detect-image', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return res.data;
};

// Fall Detection
export const getFallIncidents = async (params = {}) => {
  const res = await api.get('/falls/incidents', { params });
  return res.data;
};

export const resolveFallIncident = async (id, data = { resolved_by: 'Safety Officer', notes: '' }) => {
  const res = await api.post(`/falls/${id}/resolve`, data);
  return res.data;
};

export const getFallStats = async () => {
  const res = await api.get('/falls/stats');
  return res.data;
};

// Worker Safety Profiles
export const getWorkerProfiles = async (params = {}) => {
  const res = await api.get('/workers/profiles', { params });
  return res.data;
};

export const getWorkerHistory = async (trackId) => {
  const res = await api.get(`/workers/${trackId}/history`);
  return res.data;
};

// Reports
export const getReportSummary = async () => {
  const res = await api.get('/reports/summary');
  return res.data;
};

export const getCsvExportUrl = () => {
  const host = getBackendHost();
  return `${host}/api/reports/export/csv`;
};

export default api;
