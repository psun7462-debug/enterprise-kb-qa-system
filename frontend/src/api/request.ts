import axios, { AxiosError } from 'axios';
import message from 'ant-design-vue/es/message';
import { useAuthStore } from '@/stores/auth';

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

const request = axios.create({
  baseURL,
  timeout: 120000
});

request.interceptors.request.use((config) => {
  const authStore = useAuthStore();
  if (authStore.token) {
    config.headers.Authorization = `Bearer ${authStore.token}`;
  }
  return config;
});

request.interceptors.response.use(
  (response) => response.data,
  (error: AxiosError<{ detail?: string }>) => {
    const status = error.response?.status;
    const detail = error.response?.data?.detail || error.message || '请求失败';
    if (status === 401) {
      const authStore = useAuthStore();
      authStore.clearAuth();
    }
    message.error(detail);
    return Promise.reject(error);
  }
);

export default request;
