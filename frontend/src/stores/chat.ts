import { defineStore } from 'pinia';
import { listChatSessionsApi } from '@/api/chat';
import type { ChatSession } from '@/types';

export const useChatStore = defineStore('chat', {
  state: () => ({
    sessions: [] as ChatSession[],
    loading: false
  }),
  actions: {
    async fetchSessions(knowledgeBaseId?: number) {
      this.loading = true;
      try {
        this.sessions = await listChatSessionsApi(knowledgeBaseId);
      } finally {
        this.loading = false;
      }
    }
  }
});

