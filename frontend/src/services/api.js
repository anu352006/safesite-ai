import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

export const getDashboardStats = async () => {
  const res = await api.get('/stats/dashboard');
  return res.data;
};

export const getAnalyticsData = async () => {
  const res = await api.get('/stats/analytics');
  return res.data;
};

// Restricted Zones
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

export const seedDefaultZones = async () => {
  const res = await api.post('/zones/seed');
  return res.data;
};

// AI Detection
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

// Safety Alerts
export const getAlerts = async (params = {}) => {
  const res = await api.get('/alerts', { params });
  return res.data;
};

export const acknowledgeAlert = async (id) => {
  const res = await api.post(`/alerts/${id}/acknowledge`);
  return res.data;
};

export const deleteAlert = async (id) => {
  const res = await api.delete(`/alerts/${id}`);
  return res.data;
};

// Reports
export const getReportSummary = async () => {
  const res = await api.get('/reports/summary');
  return res.data;
};

export const getCsvExportUrl = () => '/api/reports/export/csv';

export default api;
