<template>
  <div class="auth-page">
    <div class="auth-bg-grid"></div>

    <section class="auth-shell">
      <div class="auth-card">
        <div class="auth-brand">
          <span class="auth-brand-icon"><DatabaseOutlined /></span>
          <span class="auth-brand-text">
            <strong>创建账号</strong>
            <small>注册后即可创建知识库</small>
          </span>
        </div>

        <a-form class="auth-form" layout="vertical" :model="form" @finish="handleSubmit">
          <a-form-item label="用户名" name="username" :rules="[{ required: true, min: 3, message: '用户名至少 3 位' }]">
            <a-input v-model:value="form.username" size="large" placeholder="请输入用户名" autocomplete="username">
              <template #prefix><UserOutlined /></template>
            </a-input>
          </a-form-item>
          <a-form-item label="昵称" name="nickname">
            <a-input v-model:value="form.nickname" size="large" placeholder="请输入昵称，可选">
              <template #prefix><SmileOutlined /></template>
            </a-input>
          </a-form-item>
          <a-form-item label="密码" name="password" :rules="[{ required: true, min: 6, message: '密码至少 6 位' }]">
            <a-input-password
              v-model:value="form.password"
              size="large"
              placeholder="请输入密码"
              autocomplete="new-password"
              @pressEnter="handleSubmit"
            >
              <template #prefix><LockOutlined /></template>
            </a-input-password>
          </a-form-item>
          <a-button type="primary" size="large" block html-type="submit" :loading="loading">注册并登录</a-button>
        </a-form>

        <div class="auth-footer">
          已有账号？<router-link to="/login">返回登录</router-link>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import { DatabaseOutlined, LockOutlined, SmileOutlined, UserOutlined } from '@ant-design/icons-vue';
import message from 'ant-design-vue/es/message';
import { useAuthStore } from '@/stores/auth';

const router = useRouter();
const authStore = useAuthStore();
const loading = ref(false);
const form = reactive({ username: '', nickname: '', password: '' });

async function handleSubmit() {
  loading.value = true;
  try {
    await authStore.register({ ...form, nickname: form.nickname || undefined });
    message.success('注册成功');
    router.push('/dashboard');
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.auth-page {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: 24px;
  overflow: hidden;
  background: var(--app-shell-bg);
}

.auth-bg-grid {
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0.28;
  background:
    linear-gradient(rgba(47, 52, 55, 0.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(47, 52, 55, 0.04) 1px, transparent 1px);
  background-size: 40px 40px;
  mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.64), transparent 78%);
}

.auth-shell {
  position: relative;
  z-index: 1;
  width: min(380px, 92vw);
  overflow: hidden;
  border: 1px solid var(--app-panel-border);
  border-radius: 8px;
  background: var(--app-panel-bg);
  box-shadow: var(--app-shadow-panel);
}

.auth-card {
  padding: 28px;
  background:
    linear-gradient(180deg, rgba(238, 245, 255, 0.92), rgba(255, 255, 255, 0) 118px),
    var(--app-panel-bg);
}

.auth-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 24px;
}

.auth-brand-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  flex: 0 0 auto;
  border-radius: 8px;
  color: #ffffff;
  background: var(--primary-color);
  box-shadow: 0 10px 22px rgba(22, 119, 255, 0.22);
  font-size: 21px;
}

.auth-brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  gap: 4px;
}

.auth-brand-text strong {
  color: var(--text-primary);
  font-size: 20px;
  font-weight: 800;
  line-height: 1.1;
}

.auth-brand-text small {
  color: var(--text-secondary);
  font-size: 12px;
  line-height: 1;
}

.auth-form :deep(.ant-form-item) {
  margin-bottom: 12px;
}

.auth-form :deep(.ant-form-item-label) {
  padding-bottom: 6px;
}

.auth-form :deep(.ant-form-item-label > label) {
  color: var(--text-primary);
  font-size: 13px;
  font-weight: 700;
}

.auth-form :deep(.ant-input-affix-wrapper) {
  height: 38px;
}

.auth-form :deep(.ant-btn) {
  height: 40px;
  margin-top: 6px;
  font-size: 15px;
}

.auth-footer {
  margin-top: 18px;
  color: var(--text-secondary);
  text-align: center;
}

.auth-footer a {
  color: var(--primary-color);
  font-weight: 600;
}
</style>
