import { defineStore } from 'pinia';
import { listKnowledgeBasesApi } from '@/api/knowledgeBases';
import type { KnowledgeBase } from '@/types';

export const useKbStore = defineStore('kb', {
  state: () => ({
    items: [] as KnowledgeBase[],
    loading: false
  }),
  actions: {
    async fetchList() {
      this.loading = true;
      try {
        this.items = await listKnowledgeBasesApi();
      } finally {
        this.loading = false;
      }
    }
  }
});
