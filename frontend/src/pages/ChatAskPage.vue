<template>
  <div class="chat-page">
    <main class="chat-main">
      <div class="message-scroll">
        <div v-if="!hasMessages" class="welcome">
          <h1>你好，我是知识库助手</h1>
          <div class="kb-context">{{ currentKnowledgeBaseName }}</div>
        </div>

        <article v-for="messageItem in localMessages" :key="messageItem.id" :class="['message-item', messageItem.role]">
          <div v-if="messageItem.isThinking" class="thinking-indicator" aria-live="polite">
            <span class="thinking-text">正在思考</span>
          </div>
          <div v-else class="message-content">{{ messageItem.content }}</div>
          <CitationList v-if="messageItem.citations?.length" :citations="messageItem.citations" />
        </article>
      </div>
    </main>

    <div class="composer-wrap">
      <a-button
        type="link"
        size="small"
        class="suggestion-refresh"
        :loading="suggestionLoading"
        :disabled="!selectedKnowledgeBaseId"
        @click="loadSuggestedQuestions"
      >
        换一批
      </a-button>
      <div class="suggestion-strip">
        <span class="suggestion-label">推荐问题</span>
        <button
          v-for="item in suggestedQuestions"
          :key="item.question"
          type="button"
          class="suggestion-chip"
          @click="useSuggestion(item.question)"
        >
          {{ item.question }}
        </button>
        <span v-if="!suggestionLoading && !suggestedQuestions.length" class="muted">
          {{ selectedKnowledgeBaseId ? '上传文档后会自动生成问题' : '先选择知识库' }}
        </span>
      </div>

      <div class="composer-card">
        <textarea
          v-model="question"
          class="composer-input"
          placeholder="发消息..."
          @keydown="handleComposerKeydown"
        />
        <div class="composer-footer">
          <a-button
            type="primary"
            shape="circle"
            class="composer-send"
            title="发送"
            :loading="asking"
            :disabled="!question.trim() || !selectedKnowledgeBaseId"
            @click="handleAsk"
          >
            <SendOutlined />
          </a-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import message from 'ant-design-vue/es/message';
import { SendOutlined } from '@ant-design/icons-vue';
import CitationList from '@/components/CitationList.vue';
import { askQuestionStreamApi, createChatSessionApi, getChatSessionApi, listChatSessionsApi } from '@/api/chat';
import { getSuggestedQuestionsApi, listKnowledgeBasesApi } from '@/api/knowledgeBases';
import type { ChatSession, Citation, KnowledgeBase, SuggestedQuestion } from '@/types';

interface LocalMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  isThinking?: boolean;
}

const route = useRoute();
const knowledgeBases = ref<KnowledgeBase[]>([]);
const selectedKnowledgeBaseId = ref<number | undefined>(route.query.kb ? Number(route.query.kb) : undefined);
const sessions = ref<ChatSession[]>([]);
const currentSessionId = ref<number | undefined>();
const localMessages = ref<LocalMessage[]>([]);
const suggestedQuestions = ref<SuggestedQuestion[]>([]);
const question = ref('');
const asking = ref(false);
const suggestionLoading = ref(false);
const hasMessages = computed(() => localMessages.value.length > 0);

const currentKnowledgeBaseName = computed(() => {
  const current = knowledgeBases.value.find((item) => item.id === selectedKnowledgeBaseId.value);
  return current ? `当前知识库：${current.name}` : '请先选择知识库';
});

onMounted(() => {
  initializePage();
});

watch(
  () => route.query.kb,
  async (value) => {
    const nextId = value ? Number(value) : undefined;
    if (nextId === selectedKnowledgeBaseId.value) return;
    selectedKnowledgeBaseId.value = Number.isFinite(nextId) ? nextId : knowledgeBases.value[0]?.id;
    currentSessionId.value = undefined;
    localMessages.value = [];
    question.value = '';
    await Promise.all([loadSessions(true), loadSuggestedQuestions()]);
  }
);

async function initializePage() {
  try {
    knowledgeBases.value = await listKnowledgeBasesApi();
    if (!selectedKnowledgeBaseId.value && knowledgeBases.value.length) {
      selectedKnowledgeBaseId.value = knowledgeBases.value[0].id;
    }
    await Promise.all([loadSessions(true), loadSuggestedQuestions()]);
  } catch (error) {
    console.error(error);
  }
}

async function loadSessions(restoreLatest = false) {
  sessions.value = await listChatSessionsApi(selectedKnowledgeBaseId.value);
  if (restoreLatest) {
    await restoreSessionMessages();
  }
}

async function restoreSessionMessages() {
  if (!selectedKnowledgeBaseId.value || sessions.value.length === 0) {
    currentSessionId.value = undefined;
    localMessages.value = [];
    return;
  }

  const savedSessionId = Number(localStorage.getItem(getSessionStorageKey(selectedKnowledgeBaseId.value)));
  const targetSession =
    sessions.value.find((item) => item.id === savedSessionId) ||
    sessions.value[0];

  currentSessionId.value = targetSession.id;
  localStorage.setItem(getSessionStorageKey(selectedKnowledgeBaseId.value), String(targetSession.id));

  const detail = await getChatSessionApi(targetSession.id);
  localMessages.value = detail.messages.map((item) => ({
    id: `history-${item.id}`,
    role: (item.role === 'assistant' ? 'assistant' : 'user') as 'assistant' | 'user',
    content: item.content,
    citations: item.citations_json || undefined
  }));
}

function getSessionStorageKey(knowledgeBaseId: number) {
  return `kb-chat-current-session:${knowledgeBaseId}`;
}

async function loadSuggestedQuestions() {
  if (!selectedKnowledgeBaseId.value) {
    suggestedQuestions.value = [];
    return;
  }
  suggestionLoading.value = true;
  try {
    const response = await getSuggestedQuestionsApi(selectedKnowledgeBaseId.value);
    suggestedQuestions.value = response.suggestions;
  } finally {
    suggestionLoading.value = false;
  }
}

function useSuggestion(value: string) {
  question.value = value;
}

function handleComposerKeydown(event: KeyboardEvent) {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return;
  event.preventDefault();
  handleAsk();
}

async function ensureSession(title: string) {
  if (currentSessionId.value) return currentSessionId.value;
  if (!selectedKnowledgeBaseId.value) {
    message.warning('请先选择知识库');
    throw new Error('knowledge base not selected');
  }
  const session = await createChatSessionApi({
    knowledge_base_id: selectedKnowledgeBaseId.value,
    title: title.slice(0, 40)
  });
  currentSessionId.value = session.id;
  localStorage.setItem(getSessionStorageKey(selectedKnowledgeBaseId.value), String(session.id));
  await loadSessions();
  return session.id;
}

async function handleAsk() {
  const rawQuestion = question.value.trim();
  if (!rawQuestion || asking.value) return;

  asking.value = true;
  try {
    const sessionId = await ensureSession(rawQuestion);
    question.value = '';
    localMessages.value.push({ id: `local-user-${Date.now()}`, role: 'user', content: rawQuestion });
    const assistantMessage: LocalMessage = {
      id: `local-assistant-${Date.now()}`,
      role: 'assistant',
      content: '',
      isThinking: true
    };
    localMessages.value.push(assistantMessage);
    const response = await askQuestionStreamApi(sessionId, { question: rawQuestion }, (token) => {
      assistantMessage.isThinking = false;
      assistantMessage.content += token;
    });
    if (selectedKnowledgeBaseId.value) {
      localStorage.setItem(getSessionStorageKey(selectedKnowledgeBaseId.value), String(response.session_id));
    }
    assistantMessage.isThinking = false;
    assistantMessage.content = response.answer;
    assistantMessage.citations = response.citations;
    await loadSessions();
  } catch (error) {
    const latestAssistant = [...localMessages.value].reverse().find((item) => item.role === 'assistant' && item.isThinking);
    if (latestAssistant) {
      latestAssistant.isThinking = false;
      latestAssistant.content = '回答生成失败，请稍后重试。';
    }
    console.error(error);
    message.error(error instanceof Error ? error.message : '回答生成失败');
  } finally {
    asking.value = false;
  }
}
</script>

<style scoped>
.chat-page {
  position: fixed;
  top: 0;
  right: 20px;
  bottom: 0;
  left: 240px;
  display: flex;
  flex-direction: column;
  width: 100%;
  min-width: 0;
  width: auto;
  height: auto;
  overflow: hidden;
}

.chat-main {
  flex: 1 1 auto;
  min-height: 0;
  min-width: 0;
  overflow: hidden;
}

.message-scroll {
  width: 100%;
  max-width: 780px;
  height: 100%;
  margin: 0 auto;
  overflow: auto;
  overflow-x: hidden;
  padding: 28px 12px 230px;
  scrollbar-width: none;
}

.message-scroll::-webkit-scrollbar {
  display: none;
}

.welcome {
  display: flex;
  min-height: 76px;
  align-items: center;
  justify-content: flex-start;
  flex-direction: column;
  padding-top: 0;
  margin-bottom: 22px;
  text-align: center;
}

.welcome h1 {
  margin: 0;
  color: #111827;
  font-size: 32px;
  line-height: 1.15;
}

.kb-context {
  max-width: 520px;
  margin-top: 10px;
  overflow: hidden;
  color: #6b7280;
  font-size: 14px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.message-item {
  display: grid;
  margin-bottom: 18px;
}

.message-item.user {
  justify-items: end;
}

.message-item.assistant {
  justify-items: start;
}

.message-content {
  max-width: min(720px, 88%);
  line-height: 1.75;
  white-space: pre-wrap;
}

.message-item.user .message-content {
  border-radius: 18px;
  padding: 10px 14px;
  background: #eef5ff;
}

.message-item.assistant .message-content {
  padding: 2px 0;
}

.thinking-indicator {
  display: inline-flex;
  min-height: 34px;
  align-items: center;
  gap: 10px;
  padding: 3px 0;
  color: #8b96a8;
  font-size: 17px;
  line-height: 1.5;
}

.thinking-text {
  background: linear-gradient(90deg, #9aa3af 0%, #20b486 42%, #9aa3af 78%);
  background-size: 220% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  font-weight: 500;
  -webkit-text-fill-color: transparent;
  animation: thinking-shimmer 1.65s ease-in-out infinite;
}

@keyframes thinking-shimmer {
  0% {
    background-position: 120% 0;
  }

  100% {
    background-position: -120% 0;
  }
}

.composer-wrap {
  position: fixed;
  right: 0;
  bottom: 0;
  left: 220px;
  width: 100%;
  width: auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 14px 48px 22px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0), var(--app-page-bg) 24px);
}

.suggestion-strip {
  display: flex;
  width: min(100%, 780px);
  max-width: 780px;
  min-width: 0;
  align-items: center;
  justify-content: flex-start;
  flex-wrap: nowrap;
  gap: 10px;
  margin-bottom: 8px;
  overflow-x: auto;
  overflow-y: hidden;
  padding: 0 6px 4px;
  scrollbar-width: none;
}

.suggestion-strip::-webkit-scrollbar {
  display: none;
}

.suggestion-refresh {
  margin-bottom: 2px;
  padding: 0;
  line-height: 1.4;
}

.suggestion-label {
  flex: 0 0 auto;
  margin-right: 2px;
  color: var(--text-secondary);
  font-size: 13px;
}

.suggestion-chip {
  flex: 0 0 auto;
  max-width: min(320px, 100%);
  overflow: hidden;
  border: 1px solid transparent;
  border-radius: 999px;
  padding: 6px 10px;
  color: var(--text-primary);
  background: #f3f6fb;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.suggestion-chip:hover {
  border-color: var(--primary-soft-border);
  color: var(--primary-color);
  background: #ffffff;
}

.composer-card {
  display: flex;
  min-height: 68px;
  width: min(100%, 780px);
  min-width: 0;
  flex-direction: column;
  border: 1px solid #dbe7ff;
  border-radius: 22px;
  padding: 10px 14px 8px;
  background: #ffffff;
  box-shadow: none;
  transition: border-color 0.16s ease, box-shadow 0.16s ease;
}

.composer-card:focus-within {
  border-color: #4f8cff;
  box-shadow: 0 0 0 2px rgba(79, 140, 255, 0.08);
}

.composer-input {
  min-height: 24px;
  width: 100%;
  flex: 1;
  border: 0 !important;
  outline: 0;
  padding: 0 !important;
  color: #111827;
  font-size: 15px;
  line-height: 1.5;
  resize: none;
  box-shadow: none !important;
  font-family: inherit;
}

.composer-input::placeholder {
  color: #a0a7b2;
}

.composer-footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 2px;
  color: var(--text-secondary);
  font-size: 13px;
}

.composer-send {
  width: 30px;
  height: 30px;
  flex: 0 0 auto;
}

@media (max-width: 900px) {
  .chat-page {
    position: relative;
    inset: auto;
    height: calc(100vh - 160px);
  }

  .message-scroll {
    padding-bottom: 210px;
  }

  .composer-wrap {
    right: 14px;
    left: 14px;
    padding-right: 0;
    padding-left: 0;
  }

  .welcome h1 {
    font-size: 26px;
  }
}

:global(.sider-collapsed) .chat-page {
  left: 20px;
}

:global(.sider-collapsed) .composer-wrap {
  left: 0;
}
</style>
