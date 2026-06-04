import request from './request';
import type { KnowledgeBase, SuggestedQuestionsResponse } from '@/types';

export function listKnowledgeBasesApi(params: { limit?: number; offset?: number } = {}) {
  return request.get<unknown, KnowledgeBase[]>('/knowledge-bases', {
    params: { limit: params.limit ?? 50, offset: params.offset ?? 0 }
  });
}

export function createKnowledgeBaseApi(payload: { name: string; description?: string }) {
  return request.post<unknown, KnowledgeBase>('/knowledge-bases', payload);
}

export function getKnowledgeBaseApi(id: number) {
  return request.get<unknown, KnowledgeBase>(`/knowledge-bases/${id}`);
}

export function updateKnowledgeBaseApi(id: number, payload: { name?: string; description?: string | null }) {
  return request.put<unknown, KnowledgeBase>(`/knowledge-bases/${id}`, payload);
}

export function deleteKnowledgeBaseApi(id: number) {
  return request.delete(`/knowledge-bases/${id}`);
}

export function getSuggestedQuestionsApi(id: number) {
  return request.get<unknown, SuggestedQuestionsResponse>(`/knowledge-bases/${id}/suggested-questions`);
}
