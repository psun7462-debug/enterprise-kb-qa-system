from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "企业知识库智能问答系统"
    environment: str = "development"
    debug: bool = True
    api_prefix: str = "/api/v1"
    backend_cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    secret_key: str = "change-me"
    access_token_expire_minutes: int = 60 * 24

    database_url: str = "mysql+pymysql://kb_user:kb_password@127.0.0.1:3306/enterprise_kb?charset=utf8mb4"
    redis_url: str = "redis://127.0.0.1:6379/0"
    redis_connect_timeout_seconds: float = 0.2

    upload_dir: str = "uploads"
    max_upload_size_mb: int = 20
    chroma_persist_dir: str = "chroma_data"
    chroma_collection: str = "enterprise_kb_chunks"

    ai_provider: str = "openai-compatible"
    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: str = ""
    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    chat_base_url: str = ""
    chat_api_key: str = ""
    embedding_provider: str = "api"
    embedding_base_url: str = ""
    embedding_api_key: str = ""
    local_embedding_dimensions: int = 384
    ai_timeout_seconds: int = 60
    ai_max_connections: int = 20
    ai_max_keepalive_connections: int = 10
    embedding_cache_ttl_seconds: int = 60 * 60 * 24 * 7
    suggestion_cache_ttl_seconds: int = 60 * 10

    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_recycle_seconds: int = 1800
    db_pool_timeout_seconds: int = 30

    rag_top_k: int = 5
    rag_complex_top_k: int = 7
    rag_flow_top_k: int = 8
    rag_chunk_size: int = 800
    rag_chunk_overlap: int = 120
    rag_parent_chunk_size: int = 800
    rag_child_chunk_size: int = 220
    rag_chunk_overlap_ratio: float = 0.15
    rag_min_candidate_k: int = 15
    rag_max_candidate_k: int = 40
    rag_bm25_pool_limit: int = 1000
    rag_rrf_rank_constant: int = 60
    rag_low_confidence_threshold: float = 0.16
    rag_answer_mode: str = "auto"
    rag_extractive_answer_enabled: bool = True
    rag_force_llm_for_complex_questions: bool = True
    rag_extractive_min_score: float = 0.65
    rag_extractive_candidate_min_score: float = 0.32
    rag_extractive_lexical_min_signal: float = 0.22
    rag_extractive_max_chars: int = 1100

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def root_dir(self) -> Path:
        return Path(__file__).resolve().parents[2]

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir)
        return path if path.is_absolute() else self.root_dir / path

    @property
    def chroma_path(self) -> Path:
        path = Path(self.chroma_persist_dir)
        return path if path.is_absolute() else self.root_dir / path

    @property
    def effective_chat_base_url(self) -> str:
        return (self.chat_base_url or self.ai_base_url).rstrip("/")

    @property
    def effective_chat_api_key(self) -> str:
        return self.chat_api_key or self.ai_api_key

    @property
    def effective_embedding_base_url(self) -> str:
        return (self.embedding_base_url or self.ai_base_url).rstrip("/")

    @property
    def effective_embedding_api_key(self) -> str:
        return self.embedding_api_key or self.ai_api_key


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    return settings


settings = get_settings()
