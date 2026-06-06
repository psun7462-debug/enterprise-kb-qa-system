<template>
  <div class="work-page">
    <div class="work-toolbar">
      <a-button type="primary" @click="openCreate">
        <PlusOutlined /> 新建知识库
      </a-button>
    </div>

    <div class="kb-list" :class="{ 'kb-list-empty': !kbStore.loading && kbStore.items.length === 0 }">
      <a-skeleton v-if="kbStore.loading" active />
      <a-empty v-else-if="kbStore.items.length === 0" description="暂无知识库" />
      <div v-else class="kb-grid">
        <div v-for="item in kbStore.items" :key="item.id" class="kb-card">
          <div class="kb-name">{{ item.name }}</div>
          <div class="kb-actions">
            <a-upload
              accept=".txt,text/plain"
              :show-upload-list="false"
              :custom-request="(options: any) => handleUpload(item.id, options)"
              :disabled="uploadingKnowledgeBaseId === item.id"
            >
              <a-button type="link" :loading="uploadingKnowledgeBaseId === item.id">
                <UploadOutlined /> 上传TXT
              </a-button>
            </a-upload>
            <a-button type="link" @click="router.push({ path: '/chat', query: { kb: item.id } })">
              <MessageOutlined /> 问答
            </a-button>
            <a-button type="link" @click="openEdit(item)">编辑</a-button>
            <a-popconfirm title="删除后文档、向量和历史会话会同步删除，确认继续？" @confirm="handleDelete(item.id)">
              <a-button type="link" danger>删除</a-button>
            </a-popconfirm>
          </div>
        </div>
      </div>
    </div>

    <a-modal v-model:open="modalOpen" :title="editing ? '编辑知识库' : '新建知识库'" @ok="handleSubmit">
      <a-form layout="vertical" :model="form">
        <a-form-item label="名称" required>
          <a-input v-model:value="form.name" placeholder="例如：产品手册知识库" />
        </a-form-item>
        <a-form-item label="描述">
          <a-textarea v-model:value="form.description" :rows="4" placeholder="用于记录知识库用途和资料范围" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import message from 'ant-design-vue/es/message';
import { MessageOutlined, PlusOutlined, UploadOutlined } from '@ant-design/icons-vue';
import { createKnowledgeBaseApi, deleteKnowledgeBaseApi, updateKnowledgeBaseApi } from '@/api/knowledgeBases';
import { listDocumentsApi, uploadDocumentApi } from '@/api/documents';
import { useKbStore } from '@/stores/kb';
import type { KnowledgeBase } from '@/types';

const router = useRouter();
const kbStore = useKbStore();
const modalOpen = ref(false);
const editing = ref<KnowledgeBase | null>(null);
const uploadingKnowledgeBaseId = ref<number | null>(null);
const form = reactive({ name: '', description: '' });

onMounted(() => kbStore.fetchList());

function openCreate() {
  editing.value = null;
  form.name = '';
  form.description = '';
  modalOpen.value = true;
}

function openEdit(record: KnowledgeBase) {
  editing.value = record;
  form.name = record.name;
  form.description = record.description || '';
  modalOpen.value = true;
}

async function handleSubmit() {
  if (!form.name.trim()) {
    message.warning('请输入知识库名称');
    return;
  }
  if (editing.value) {
    await updateKnowledgeBaseApi(editing.value.id, { name: form.name, description: form.description || null });
    message.success('知识库已更新');
  } else {
    await createKnowledgeBaseApi({ name: form.name, description: form.description || undefined });
    message.success('知识库已创建');
  }
  modalOpen.value = false;
  await kbStore.fetchList();
}

async function handleDelete(id: number) {
  await deleteKnowledgeBaseApi(id);
  message.success('知识库已删除');
  await kbStore.fetchList();
}

async function handleUpload(knowledgeBaseId: number, options: any) {
  const file = options.file as File;
  if (!file.name.toLowerCase().endsWith('.txt')) {
    message.warning('MVP 阶段仅支持 TXT 文件');
    options.onError?.();
    return;
  }

  uploadingKnowledgeBaseId.value = knowledgeBaseId;
  try {
    const document = await uploadDocumentApi(knowledgeBaseId, file);
    message.info('文档已上传，正在后台解析和向量化');
    options.onSuccess?.(document);
    pollDocumentStatus(knowledgeBaseId, document.id);
  } catch (error) {
    options.onError?.(error);
  } finally {
    uploadingKnowledgeBaseId.value = null;
  }
}

function pollDocumentStatus(knowledgeBaseId: number, documentId: number, attempts = 20) {
  if (attempts <= 0) return;
  window.setTimeout(async () => {
    const documents = await listDocumentsApi(knowledgeBaseId);
    const document = documents.find((item) => item.id === documentId);
    if (!document || document.status === 'processing') {
      pollDocumentStatus(knowledgeBaseId, documentId, attempts - 1);
      return;
    }
    if (document.status === 'success') {
      message.success('文档解析和向量化完成');
    } else {
      message.warning(document.error_message || '文档处理失败');
    }
  }, 1500);
}
</script>

<style scoped>
.work-page {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 14px;
  min-height: calc(100vh - 42px);
  margin-top: -44px;
  padding: 0 220px 0 0;
  background: var(--app-page-bg);
}

.kb-list {
  flex: 1 1 auto;
  min-height: 0;
  padding: 0;
}

.kb-list-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: -220px;
}

.work-toolbar {
  position: absolute;
  top: 0;
  right: 4px;
  z-index: 10;
  display: flex;
  justify-content: flex-end;
  margin-bottom: 0;
}

.work-toolbar :deep(.ant-btn) {
  height: 38px;
  border-radius: 12px;
  padding-inline: 16px;
  font-size: 14px;
  font-weight: 600;
}

.kb-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, 220px);
  align-content: start;
  justify-content: start;
  gap: 12px;
}

.kb-card {
  display: flex;
  width: 220px;
  min-height: 132px;
  flex-direction: column;
  justify-content: space-between;
  border: 1px solid #e3eaf5;
  border-radius: 12px;
  padding: 16px 16px 8px;
  background: #ffffff;
  transition: border-color 0.16s ease, box-shadow 0.16s ease, transform 0.16s ease;
}

.kb-card:hover {
  border-color: #bcd2ff;
  box-shadow: 0 12px 30px rgba(16, 24, 40, 0.08);
  transform: translateY(-1px);
}

.kb-name {
  display: -webkit-box;
  color: var(--primary-color);
  font-size: 15px;
  font-weight: 700;
  text-align: left;
  line-height: 1.5;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}

.kb-actions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: center;
  gap: 8px 12px;
  margin-top: 14px;
  white-space: nowrap;
}

.kb-actions :deep(.ant-btn-link) {
  height: 24px;
  padding: 0;
  font-size: 13px;
  line-height: 24px;
}

.kb-actions :deep(.ant-upload) {
  line-height: 24px;
}

@media (max-width: 680px) {
  .work-page {
    padding-right: 0;
  }

  .work-toolbar {
    position: static;
  }

  .kb-list-empty {
    margin-right: 0;
  }

  .kb-grid {
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  }

  .kb-card {
    width: 100%;
  }
}
</style>
