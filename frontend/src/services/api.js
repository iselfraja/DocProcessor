import axios from 'axios';

const API_BASE = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE,
});

export const uploadDocument = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await api.post('/upload', formData);
  return response.data;
};

export const getDocuments = async (params = {}) => {
  const response = await api.get('/documents', { params });
  return response.data;
};

export const getDocument = async (id) => {
  const response = await api.get(`/documents/${id}`);
  return response.data;
};

export const getProgress = async (id) => {
  const response = await api.get(`/documents/${id}/progress`);
  return response.data;
};

export const updateDocument = async (id, data) => {
  const response = await api.put(`/documents/${id}`, data);
  return response.data;
};

export const finalizeDocument = async (id) => {
  const response = await api.post(`/documents/${id}/finalize`);
  return response.data;
};

export const retryDocument = async (id) => {
  const response = await api.post(`/documents/${id}/retry`);
  return response.data;
};

export const exportDocument = async (id, format) => {
  const response = await api.get(`/documents/${id}/export/${format}`, {
    responseType: 'blob',
  });
  return response;
};