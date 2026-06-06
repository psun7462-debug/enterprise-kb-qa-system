<template>
  <div class="history-page">
    <section class="session-panel work-panel">
      <a-skeleton v-if="loading" active />
      <a-empty v-else-if="sessions.length === 0" description="暂无历史会话" />
      <div v-else class="work-list">
        <div
          v-for="item in sessions"
          :key="item.id"
          :class="['session-row', 'work-row', { active: item.id === detail?.id }]"
          @click="selectSession(item.id)"
        >
          <button type="button" class="session-title">
            {{ item.title }}
          </button>
          <a-popconfirm title="确认删除该历史会话？" @confirm.stop="deleteSession(item.id)">
            <a-button type="link" danger @click.stop>删除</a-button>
          </a-popconfirm>
        </div>
      </div>
    </section>

    <section class="detail-panel work-panel">
      <a-empty v-if="!detail" description="请选择一个历史会话" />
      <template v-else>
        <div class="detail-title">{{ detail.title }}</div>
        <div v-for="messageItem in detail.messages" :key="messageItem.id" :class="['history-message', messageItem.role]">
          <div class="message-role">{{ messageItem.role === 'assistant' ? '助手' : '我' }}</div>
          <div class="message-content">{{ messageItem.content }}</div>
          <CitationList v-if="messageItem.citations_json?.length" :citations="messageItem.citations_json" />
        </div>
      </template>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import message from 'ant-design-vue/es/message';
import CitationList from '@/components/CitationList.vue';
import { deleteChatSessionApi, getChatSessionApi, listChatSessionsApi } from '@/api/chat';
import type { ChatSession, ChatSessionDetail } from '@/types';

const sessions = ref<ChatSession[]>([]);
const detail = ref<ChatSessionDetail | null>(null);
const loading = ref(false);

onMounted(fetchSessions);

async function fetchSessions() {
  loading.value = true;
  try {
    sessions.value = await listChatSessionsApi();
  } finally {
    loading.value = false;
  }
}

async function selectSession(sessionId: number) {
  detail.value = await getChatSessionApi(sessionId);
}

async function deleteSession(sessionId: number) {
  await deleteChatSessionApi(sessionId);
  message.success('历史会话已删除');
  if (detail.value?.id === sessionId) detail.value = null;
  await fetchSessions();
}
</script>

<style scoped>
.history-page {
  display: grid;
  grid-template-columns: minmax(260px, 340px) minmax(0, 1fr);
  gap: 12px;
  min-height: calc(100vh - 40px);
}

.session-panel,
.detail-panel {
  min-height: 0;
  padding: 12px;
}

.session-panel {
  overflow: auto;
}

.session-row {
  grid-template-columns: minmax(0, 1fr) auto;
  cursor: pointer;
}

.session-row.active {
  border-color: var(--primary-soft-border);
  background: var(--primary-soft-bg);
}

.session-title {
  overflow: hidden;
  border: 0;
  padding: 0;
  color: var(--text-primary);
  background: transparent;
  cursor: pointer;
  font: inherit;
  font-weight: 650;
  text-align: left;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.detail-panel {
  overflow: auto;
}

.detail-title {
  margin-bottom: 12px;
  color: var(--text-primary);
  font-weight: 700;
}

.history-message {
  margin-bottom: 12px;
  padding: 12px 14px;
  border: 1px solid var(--app-panel-border-soft);
  border-radius: 8px;
  background: #ffffff;
}

.history-message.user {
  border-color: #d6e8ff;
  background: #f7fbff;
}

.message-role {
  margin-bottom: 6px;
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 700;
}

.message-content {
  line-height: 1.7;
  white-space: pre-wrap;
}

@media (max-width: 900px) {
  .history-page {
    grid-template-columns: 1fr;
  }
}
</style>
