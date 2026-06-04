<template>
  <router-view v-slot="{ Component }">
    <component :is="Component" v-if="Component" />
    <div v-else class="app-loading">页面加载中...</div>
  </router-view>
</template>

<style scoped>
.app-loading {
  display: flex;
  min-height: 100vh;
  align-items: center;
  justify-content: center;
  color: #475467;
  font-size: 15px;
}
</style>
