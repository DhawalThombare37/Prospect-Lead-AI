import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { authClient } from '../auth';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
});

apiClient.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  const { data, error } = await authClient.getSession();
  if (error) throw error;

  const token = data?.session?.token;
  if (!token) throw new Error('Your session has expired. Please sign in again.');
  config.headers.Authorization = `Bearer ${token}`;
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    return Promise.reject(error);
  }
);
