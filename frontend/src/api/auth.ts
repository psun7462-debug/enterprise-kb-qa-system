import request from './request';
import type { TokenResponse, User } from '@/types';

export function registerApi(payload: { username: string; password: string; nickname?: string }) {
  return request.post<unknown, TokenResponse>('/auth/register', payload);
}

export function loginApi(payload: { username: string; password: string }) {
  return request.post<unknown, TokenResponse>('/auth/login', payload);
}

export function meApi() {
  return request.get<unknown, User>('/users/me');
}

export function logoutApi() {
  return request.post<unknown, { message: string }>('/auth/logout');
}

