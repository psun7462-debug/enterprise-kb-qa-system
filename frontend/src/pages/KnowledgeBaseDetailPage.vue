<template>
  <div class="work-page">
    <div class="work-toolbar">
      <a-button @click="router.push('/knowledge-bases')">
        <ArrowLeftOutlined /> 返回
      </a-button>
      <a-button type="primary" @click="router.push({ path: '/chat', query: { kb: knowledgeBaseId } })">
        <MessageOutlined /> 开始问答
      </a-button>
    </div>

    <div class="detail-grid">
      <section class="upload-panel work-panel">
        <a-upload-dragger
          accept=".txt,text/plain"
          :show-upload-list="false"
          :custom-request="handleUpload"
          :disabled="uploading"
        >
          <p class="upload-icon"><InboxOutlined /></p>
          <p class="upload-main">上传 TXT 文档</p>
          <p class="muted">拖拽或点击上传</p>
        </a-upload-dragger>
        <a-alert
          v-if="uploading"
          class="upload-alert"
          type="info"
          message="正在上传文档"
          show-icon
        />
      </section>

      <section class="document-panel work-panel">
        <div class="document-head">
          <strong>{{ knowledgeBase?.name || '文档列表' }}</strong>
          <a-button size="small" @click="fetchDocuments">刷新</a-button>
        </div>

        <a-skeleton v-if="loading" active />
        <a-empty v-else-if="documents.length === 0" description="暂无文档" />
        <div v-else class="work-list">
          <div v-for="item in documents" :key="item.id" class="document-row work-row">
            <div class="document-main">
              <strong>{{ item.filename }}</strong>
              <span v-if="item.status === 'failed' && item.error_message" class="error-text">
                {{ item.error_message }}
              </span>
            </div>
            <a-tag :color="statusColor(item.status)">{{ statusText(item.status) }}</a-tag>
            <span class="chunk-count">{{ item.chunk_count }} 片段</span>
            <div class="row-actions">
              <a-button type="link" :disabled="item.chunk_count === 0" @click="openChunks(item.id)">查看片段</a-button>
              <a-popconfirm title="确认删除该文档及对应向量？" @confirm="handleDeleteDocument(item.id)">
                <a-button type="link" danger>删除</a-button>
              </a-popconfirm>
            </div>
          </div>
        </div>
      </section>
    </div>

    <a-drawer v-model:open="chunkDrawerOpen" title="文档切分片段" width="720">
      <a-list :data-source="chunks" :loading="chunkLoading">
        <template #renderItem="{ item }">
          <a-list-item>
            <div class="chunk">
              <div class="chunk-title">片段 {{ item.chunk_index }} · {{ item.vector_id }}</div>
              <div class="chunk-content">{{ item.content }}</div>
            </div>
          </a-list-item>
        </template>
      </a-list>
    </a-drawer>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import message from 'ant-design-vue/es/message';
import { ArrowLeftOutlined, InboxOutlined, MessageOutlined } from '@ant-design/icons-vue';
import { getKnowledgeBaseApi } from '@/api/knowledgeBases';
import { deleteDocumentApi, listDocumentChunksApi, listDocumentsApi, uploadDocumentApi } from '@/api/documents';
import type { DocumentChunk, DocumentItem, KnowledgeBase } from '@/types';

const route = useRoute();
const router = useRouter();
const knowledgeBaseId = Number(route.params.id);
const knowledgeBase = ref<KnowledgeBase | null>(null);
const documents = ref<DocumentItem[]>([]);
const chunks = ref<DocumentChunk[]>([]);
const loading = ref(false);
const uploading = ref(false);
const chunkLoading = ref(false);
const chunkDrawerOpen = ref(false);

onMounted(async () => {
  await Promise.all([fetchKnowledgeBase(), fetchDocuments()]);
});

async function fetchKnowledgeBase() {
  knowledgeBase.value = await getKnowledgeBaseApi(knowledgeBaseId);
}

async function fetchDocuments() {
  loading.value = true;
  try {
    documents.value = await listDocumentsApi(knowledgeBaseId);
  } finally {
    loading.value = false;
  }
}

async function handleUpload(options: any) {
  const file = options.file as File;
  if (!file.name.toLowerCase().endsWith('.txt')) {
    message.warning('MVP 阶段仅支持 TXT 文件');
    options.onError?.();
    return;
  }
  uploading.value = true;
  try {
    const document = await uploadDocumentApi(knowledgeBaseId, file);
    message.info('文档已上传，正在后台解析和向量化');
    options.onSuccess?.(document);
    await fetchDocuments();
    pollDocumentStatus(document.id);
  } catch (error) {
    options.onError?.(error);
  } finally {
    uploading.value = false;
  }
}

function pollDocumentStatus(documentId: number, attempts = 20) {
  if (attempts <= 0) return;
  window.setTimeout(async () => {
    await fetchDocuments();
    const document = documents.value.find((item) => item.id === documentId);
    if (!document || document.status === 'processing') {
      pollDocumentStatus(documentId, attempts - 1);
      return;
    }
    if (document.status === 'success') {
      message.success('文档解析和向量化完成');
    } else {
      message.warning(document.error_message || '文档处理失败');
    }
  }, 1500);
}

async function openChunks(documentId: number) {
  chunkDrawerOpen.value = true;
  chunkLoading.value = true;
  try {
    chunks.value = await listDocumentChunksApi(documentId);
  } finally {
    chunkLoading.value = false;
  }
}

async function handleDeleteDocument(documentId: number) {
  await deleteDocumentApi(documentId);
  message.success('文档已删除');
  await fetchDocuments();
}

function statusText(status: string) {
  return { success: '成功', failed: '失败', processing: '处理中' }[status] || status;
}

function statusColor(status: string) {
  return { success: 'blue', failed: 'red', processing: 'orange' }[status] || 'default';
}
</script>

<style scoped>
.detail-grid {
  display: grid;
  grid-template-columns: minmax(200px, 240px) minmax(0, 1fr);
  gap: 12px;
}

.upload-panel,
.document-panel {
  padding: 12px;
}

.upload-icon {
  color: var(--primary-color);
  font-size: 30px;
}

.upload-main {
  margin-bottom: 2px;
  color: var(--text-primary);
  font-weight: 700;
}

.upload-alert {
  margin-top: 12px;
}

.upload-panel :deep(.ant-upload-drag) {
  min-height: 176px;
}

.upload-panel :deep(.ant-upload-btn) {
  padding: 24px 12px;
}

.document-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.document-row {
  grid-template-columns: minmax(0, 1fr) auto auto auto;
}

.document-main {
  display: grid;
  gap: 4px;
  min-width: 0;
}

.document-main strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.error-text {
  color: #d92d20;
  font-size: 12px;
}

.chunk-count {
  color: var(--text-secondary);
  font-size: 13px;
  white-space: nowrap;
}

.row-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}

.chunk {
  width: 100%;
}

.chunk-title {
  margin-bottom: 8px;
  color: var(--text-secondary);
  font-size: 13px;
}

.chunk-content {
  line-height: 1.65;
  white-space: pre-wrap;
}

@media (max-width: 980px) {
  .detail-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .document-row {
    grid-template-columns: 1fr;
  }

  .row-actions {
    justify-content: flex-start;
  }
}
</style>
