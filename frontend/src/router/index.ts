import { createRouter, createWebHistory } from 'vue-router';
import { useAuthStore } from '@/stores/auth';

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/knowledge-bases' },
    { path: '/login', name: 'login', component: () => import('@/pages/LoginPage.vue'), meta: { public: true } },
    { path: '/register', name: 'register', component: () => import('@/pages/RegisterPage.vue'), meta: { public: true } },
    {
      path: '/',
      component: () => import('@/layouts/AppLayout.vue'),
      children: [
        { path: 'dashboard', name: 'dashboard', component: () => import('@/pages/DashboardPage.vue') },
        { path: 'knowledge-bases', name: 'knowledgeBases', component: () => import('@/pages/KnowledgeBaseListPage.vue') },
        { path: 'knowledge-bases/:id', name: 'knowledgeBaseDetail', component: () => import('@/pages/KnowledgeBaseDetailPage.vue') },
        { path: 'chat', name: 'chat', component: () => import('@/pages/ChatAskPage.vue') },
        { path: 'history', name: 'history', component: () => import('@/pages/HistoryPage.vue') },
        { path: 'settings', name: 'settings', component: () => import('@/pages/SettingsPage.vue') }
      ]
    }
  ]
});

router.beforeEach(async (to) => {
  const authStore = useAuthStore();
  if (to.meta.public) {
    return '/knowledge-bases';
  }
  await authStore.ensureDemoAuth();
  return true;
});

export default router;
