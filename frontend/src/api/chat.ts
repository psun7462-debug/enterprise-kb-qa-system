import request from './request';
import { useAuthStore } from '@/stores/auth';
import type { ChatAskResponse, ChatMetadataFilter, ChatSession, ChatSessionDetail, ChatStreamDone, ChatStreamEvent } from '@/types';

export interface ChatAskPayload {
  question: string;
  top_k?: number;
  metadata_filter?: ChatMetadataFilter | null;
}

export function createChatSessionApi(payload: { knowledge_base_id: number; title?: string }) {
  return request.post<unknown, ChatSession>('/chat/sessions', payload);
}

export function listChatSessionsApi(knowledgeBaseId?: number) {
  return request.get<unknown, ChatSession[]>('/chat/sessions', {
    params: knowledgeBaseId ? { knowledge_base_id: knowledgeBaseId, limit: 50, offset: 0 } : { limit: 50, offset: 0 }
  });
}

export function getChatSessionApi(sessionId: number) {
  return request.get<unknown, ChatSessionDetail>(`/chat/sessions/${sessionId}`);
}

export function askQuestionApi(sessionId: number, payload: ChatAskPayload) {
  return request.post<unknown, ChatAskResponse>(`/chat/sessions/${sessionId}/messages`, payload);
}

export async function askQuestionStreamApi(
  sessionId: number,
  payload: ChatAskPayload,
  onToken: (token: string) => void
) {
  const baseURL = import.meta.env.VITE_API_BASE_URL || '/api/v1';
  const authStore = useAuthStore();
  const response = await fetch(`${baseURL}/chat/sessions/${sessionId}/messages/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      ...(authStore.token ? { Authorization: `Bearer ${authStore.token}` } : {})
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok || !response.body) {
    const detail = await response.text();
    throw new Error(detail || '流式问答请求失败');
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';
  let doneEvent: ChatStreamDone | undefined;

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split('\n\n');
    buffer = parts.pop() || '';

    for (const part of parts) {
      const line = part.split('\n').find((item) => item.startsWith('data:'));
      if (!line) continue;
      const event = JSON.parse(line.slice(5).trim()) as ChatStreamEvent;
      if (event.type === 'token') {
        onToken(event.content);
      } else if (event.type === 'error') {
        throw new Error(event.message);
      } else if (event.type === 'done') {
        doneEvent = event;
      }
    }
  }

  if (!doneEvent) {
    throw new Error('流式问答未返回完成事件');
  }
  return doneEvent;
}

export function deleteChatSessionApi(sessionId: number) {
  return request.delete(`/chat/sessions/${sessionId}`);
}
