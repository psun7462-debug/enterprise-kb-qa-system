import { defineStore } from 'pinia';
import { loginApi, logoutApi, meApi, registerApi } from '@/api/auth';
import type { User } from '@/types';

const TOKEN_KEY = 'enterprise_kb_token';
const DEMO_LOGIN = { username: 'demo', password: 'demo123456' };

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: null as User | null
  }),
  actions: {
    setAuth(token: string, user: User) {
      this.token = token;
      this.user = user;
      localStorage.setItem(TOKEN_KEY, token);
    },
    clearAuth() {
      this.token = '';
      this.user = null;
      localStorage.removeItem(TOKEN_KEY);
    },
    async login(payload: { username: string; password: string }) {
      const data = await loginApi(payload);
      this.setAuth(data.access_token, data.user);
    },
    async register(payload: { username: string; password: string; nickname?: string }) {
      const data = await registerApi(payload);
      this.setAuth(data.access_token, data.user);
    },
    async fetchCurrentUser() {
      if (!this.token) return null;
      const user = await meApi();
      this.user = user;
      return user;
    },
    async ensureDemoAuth() {
      if (this.token) {
        try {
          await this.fetchCurrentUser();
          return;
        } catch {
          this.clearAuth();
        }
      }
      const data = await loginApi(DEMO_LOGIN);
      this.setAuth(data.access_token, data.user);
    },
    async logout() {
      try {
        if (this.token) await logoutApi();
      } finally {
        this.clearAuth();
      }
    }
  }
});
