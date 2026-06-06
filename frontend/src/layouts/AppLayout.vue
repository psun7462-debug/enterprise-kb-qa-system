<template>
  <a-layout class="app-layout">
    <a-layout-sider class="app-sider" :width="220" theme="light">
      <div class="app-brand">
        <span class="app-brand-icon">
          <DatabaseOutlined />
        </span>
        <span class="app-brand-text">
          <strong>企业知识库</strong>
          <small>智能问答中心</small>
        </span>
      </div>

      <a-menu :selected-keys="[selectedKey]" theme="light" mode="inline" @click="handleMenuClick">
        <a-menu-item key="/knowledge-bases"><FolderOpenOutlined /><span>知识库</span></a-menu-item>
        <a-menu-item key="/chat"><MessageOutlined /><span>智能问答</span></a-menu-item>
      </a-menu>
    </a-layout-sider>

    <a-layout class="app-main">
      <a-layout-content class="app-content">
        <router-view />
      </a-layout-content>
    </a-layout>
  </a-layout>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import {
  DatabaseOutlined,
  FolderOpenOutlined,
  MessageOutlined
} from '@ant-design/icons-vue';
import type { MenuProps } from 'ant-design-vue/es/menu';

const route = useRoute();
const router = useRouter();

const selectedKey = computed(() => {
  if (route.path.startsWith('/chat')) return '/chat';
  return '/knowledge-bases';
});

const handleMenuClick: MenuProps['onClick'] = ({ key }) => {
  if (route.path !== key) {
    router.push(String(key));
  }
};
</script>

<style scoped>
.app-layout {
  min-height: 100vh;
  background: var(--app-shell-bg);
}

.app-sider {
  position: fixed !important;
  inset: 0 auto 0 0;
  z-index: 20;
  overflow: hidden;
  padding: 14px 12px;
  background: var(--app-shell-bg) !important;
  border-right: 1px solid var(--app-panel-border);
  transition: transform 0.18s ease;
}

.app-sider :deep(.ant-layout-sider-children) {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.app-brand {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
  padding: 8px 8px 16px;
  border-bottom: 1px solid var(--app-panel-border);
}

.app-brand-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  flex: 0 0 auto;
  border-radius: 8px;
  color: #ffffff;
  background: var(--primary-color);
  font-size: 18px;
}

.app-brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.app-brand-text strong {
  color: var(--text-primary);
  font-size: 17px;
  font-weight: 700;
  line-height: 1.25;
}

.app-brand-text small {
  margin-top: 4px;
  color: var(--text-secondary);
  font-size: 12px;
  line-height: 1;
}

.app-sider :deep(.ant-menu) {
  flex: 0 0 auto;
  min-height: auto;
  overflow: visible;
  padding: 4px 0;
  background: transparent;
  border-inline-end: none !important;
}

.app-sider :deep(.ant-menu-item) {
  position: relative;
  width: 100%;
  height: 42px;
  margin: 2px 0;
  border-radius: 12px !important;
  color: var(--text-primary);
  line-height: 42px;
}

.app-sider :deep(.ant-menu-item:hover) {
  color: var(--text-primary);
  background: #f4f4f5 !important;
}

.app-sider :deep(.ant-menu-item-selected) {
  color: #111827 !important;
  background: #eceef2 !important;
  box-shadow: none;
  font-weight: 700;
}

.app-sider :deep(.ant-menu-item-selected::after) {
  display: none;
}

.app-main {
  width: calc(100vw - 220px);
  min-width: 0;
  height: 100vh;
  margin-left: 220px;
  overflow: hidden;
  background: var(--app-page-bg);
  transition: width 0.18s ease, margin-left 0.18s ease;
}

.app-content {
  width: 100%;
  min-width: 0;
  height: 100vh;
  overflow: auto;
  overflow-x: hidden;
  padding: 56px 20px 20px;
  background: var(--app-page-bg);
}

@media (max-width: 900px) {
  .app-layout {
    display: block;
  }

  .app-sider {
    position: static !important;
    width: 100% !important;
    min-width: 0 !important;
    max-width: none !important;
    height: auto;
    padding: 10px 12px;
    border-right: 0;
    border-bottom: 1px solid var(--app-panel-border);
  }

  .app-sider :deep(.ant-layout-sider-children) {
    display: block;
    height: auto;
  }

  .app-brand {
    margin-bottom: 10px;
    padding: 6px 4px 12px;
  }

  .app-sider :deep(.ant-menu) {
    display: flex;
    gap: 6px;
    overflow-x: auto;
    overflow-y: hidden;
    padding-bottom: 2px;
  }

  .app-sider :deep(.ant-menu-item) {
    flex: 0 0 auto;
    width: auto !important;
    margin: 0;
    padding-inline: 14px !important;
  }

  .app-main {
    width: 100% !important;
    flex: none !important;
    height: auto;
    min-height: 100vh;
    margin-left: 0;
    overflow: visible;
  }

  .app-content {
    width: 100%;
    height: auto;
    min-height: 100vh;
    overflow: visible;
    overflow-x: hidden;
    padding: 18px 14px;
  }

}
</style>
