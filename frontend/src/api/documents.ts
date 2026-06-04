import request from './request';
import type { DocumentChunk, DocumentItem } from '@/types';

export function uploadDocumentApi(knowledgeBaseId: number, file: File) {
  const formData = new FormData();
  formData.append('file', file);
  return request.post<unknown, DocumentItem>(`/knowledge-bases/${knowledgeBaseId}/documents`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
}

export function listDocumentsApi(knowledgeBaseId: number, params: { limit?: number; offset?: number } = {}) {
  return request.get<unknown, DocumentItem[]>(`/knowledge-bases/${knowledgeBaseId}/documents`, {
    params: { limit: params.limit ?? 50, offset: params.offset ?? 0 }
  });
}

export function deleteDocumentApi(documentId: number) {
  return request.delete(`/documents/${documentId}`);
}

export function listDocumentChunksApi(documentId: number, params: { limit?: number; offset?: number } = {}) {
  return request.get<unknown, DocumentChunk[]>(`/documents/${documentId}/chunks`, {
    params: { limit: params.limit ?? 200, offset: params.offset ?? 0 }
  });
}
