import request from './request';
import type { ChatAskResponse, ChatSession, ChatSessionDetail } from '@/types';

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

export function askQuestionApi(sessionId: number, payload: { question: string; top_k?: number }) {
  return request.post<unknown, ChatAskResponse>(`/chat/sessions/${sessionId}/messages`, payload);
}

export function deleteChatSessionApi(sessionId: number) {
  return request.delete(`/chat/sessions/${sessionId}`);
}
