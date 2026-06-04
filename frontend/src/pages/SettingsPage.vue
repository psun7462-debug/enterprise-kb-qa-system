<template>
  <div class="settings-panel work-panel">
    <a-skeleton v-if="!runtime" active />
    <div v-else class="settings-list">
      <div class="setting-row">
        <span>应用</span>
        <strong>{{ runtime.app_name }}</strong>
      </div>
      <div class="setting-row">
        <span>环境</span>
        <strong>{{ runtime.environment }}</strong>
      </div>
      <div class="setting-row">
        <span>AI Provider</span>
        <strong>{{ runtime.ai_provider }}</strong>
      </div>
      <div class="setting-row">
        <span>API Base URL</span>
        <a-tag :color="runtime.ai_base_url_configured ? 'blue' : 'orange'">
          {{ runtime.ai_base_url_configured ? '已配置' : '未配置' }}
        </a-tag>
      </div>
      <div class="setting-row">
        <span>API Key</span>
        <a-tag :color="runtime.ai_api_key_configured ? 'blue' : 'orange'">
          {{ runtime.ai_api_key_configured ? '已配置' : '未配置' }}
        </a-tag>
      </div>
      <div class="setting-row">
        <span>Chat 模型</span>
        <strong>{{ runtime.chat_model }}</strong>
      </div>
      <div class="setting-row">
        <span>Embedding</span>
        <strong>{{ runtime.embedding_provider }} / {{ runtime.embedding_model }}</strong>
      </div>
      <div class="setting-row">
        <span>Chroma</span>
        <strong>{{ runtime.chroma_persist_dir }}</strong>
      </div>
      <div class="setting-row">
        <span>MySQL</span>
        <a-tag :color="runtime.mysql_connected ? 'blue' : 'red'">
          {{ runtime.mysql_connected ? '已连接' : '未连接' }}
        </a-tag>
      </div>
      <div class="setting-row">
        <span>Redis</span>
        <a-tag :color="runtime.redis_connected ? 'blue' : 'orange'">
          {{ runtime.redis_connected ? '已连接' : '未连接' }}
        </a-tag>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { getRuntimeSettingsApi } from '@/api/settings';
import type { RuntimeSettings } from '@/types';

const runtime = ref<RuntimeSettings | null>(null);

onMounted(fetchRuntime);

async function fetchRuntime() {
  runtime.value = await getRuntimeSettingsApi();
}
</script>

<style scoped>
.settings-panel {
  padding: 12px;
}

.settings-list {
  display: grid;
  gap: 8px;
}

.setting-row {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr);
  align-items: center;
  gap: 12px;
  min-height: 44px;
  border: 1px solid var(--app-panel-border-soft);
  border-radius: 8px;
  padding: 8px 12px;
  background: #ffffff;
}

.setting-row span {
  color: var(--text-secondary);
  font-size: 13px;
}

.setting-row strong {
  overflow: hidden;
  color: var(--text-primary);
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
}

@media (max-width: 680px) {
  .setting-row {
    grid-template-columns: 1fr;
  }
}
</style>
