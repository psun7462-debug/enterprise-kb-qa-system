<template>
  <div class="work-page">
    <div class="work-toolbar">
      <a-button type="primary" @click="router.push('/knowledge-bases')">
        <FolderAddOutlined /> 新建知识库
      </a-button>
      <a-button @click="router.push('/chat')">
        <MessageOutlined /> 开始问答
      </a-button>
    </div>

    <div class="metric-grid">
      <div class="metric-card work-panel">
        <span>知识库</span>
        <strong>{{ kbStore.items.length }}</strong>
      </div>
      <div class="metric-card work-panel">
        <span>历史会话</span>
        <strong>{{ chatStore.sessions.length }}</strong>
      </div>
      <div class="metric-card work-panel">
        <span>当前用户</span>
        <strong>{{ authStore.user?.nickname || '-' }}</strong>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { FolderAddOutlined, MessageOutlined } from '@ant-design/icons-vue';
import { useAuthStore } from '@/stores/auth';
import { useChatStore } from '@/stores/chat';
import { useKbStore } from '@/stores/kb';

const router = useRouter();
const authStore = useAuthStore();
const kbStore = useKbStore();
const chatStore = useChatStore();

onMounted(async () => {
  await Promise.all([kbStore.fetchList(), chatStore.fetchSessions()]);
});
</script>

<style scoped>
.metric-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.metric-card {
  display: grid;
  gap: 6px;
  padding: 16px;
}

.metric-card span {
  color: var(--text-secondary);
  font-size: 13px;
}

.metric-card strong {
  color: var(--text-primary);
  font-size: 26px;
  line-height: 1.2;
}

@media (max-width: 760px) {
  .metric-grid {
    grid-template-columns: 1fr;
  }
}
</style>
