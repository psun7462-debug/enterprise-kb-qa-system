export interface User {
  id: number;
  username: string;
  nickname: string;
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface KnowledgeBase {
  id: number;
  user_id: number;
  name: string;
  description?: string | null;
  created_at: string;
  updated_at: string;
}

export interface SuggestedQuestion {
  question: string;
  source_document?: string | null;
  source_preview?: string | null;
}

export interface SuggestedQuestionsResponse {
  knowledge_base_id: number;
  suggestions: SuggestedQuestion[];
}

export interface DocumentItem {
  id: number;
  user_id: number;
  knowledge_base_id: number;
  filename: string;
  file_type: string;
  status: 'processing' | 'success' | 'failed' | string;
  error_message?: string | null;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface DocumentChunk {
  id: number;
  user_id: number;
  knowledge_base_id: number;
  document_id: number;
  chunk_index: number;
  content: string;
  vector_id: string;
  created_at: string;
}

export interface Citation {
  document_id: number;
  document_name: string;
  chunk_index: number;
  content: string;
  score: number;
}

export interface RetrievedChunk extends Citation {
  vector_id: string;
}

export interface ChatMetadataFilter {
  document_ids?: number[] | null;
  file_types?: string[] | null;
  categories?: string[] | null;
  created_after?: string | null;
  created_before?: string | null;
}

export interface ChatSession {
  id: number;
  user_id: number;
  knowledge_base_id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: number;
  session_id: number;
  user_id: number;
  role: 'user' | 'assistant' | string;
  content: string;
  citations_json?: Citation[] | null;
  created_at: string;
}

export interface ChatSessionDetail extends ChatSession {
  messages: ChatMessage[];
}

export interface ChatAskResponse {
  session_id: number;
  answer: string;
  citations: Citation[];
  retrieved_chunks: RetrievedChunk[];
  metrics?: ChatMetrics | null;
}

export interface ChatMetrics {
  embedding_ms: number;
  retrieval_ms: number;
  generation_ms: number;
  total_ms: number;
}

export interface ChatStreamDone extends ChatAskResponse {
  type: 'done';
}

export type ChatStreamEvent =
  | { type: 'token'; content: string }
  | { type: 'error'; message: string }
  | ChatStreamDone;

export interface RuntimeSettings {
  app_name: string;
  environment: string;
  ai_provider: string;
  ai_base_url_configured: boolean;
  ai_api_key_configured: boolean;
  chat_model: string;
  chat_base_url_configured: boolean;
  chat_api_key_configured: boolean;
  embedding_provider: string;
  embedding_model: string;
  embedding_base_url_configured: boolean;
  embedding_api_key_configured: boolean;
  chroma_persist_dir: string;
  mysql_connected: boolean;
  redis_connected: boolean;
}
