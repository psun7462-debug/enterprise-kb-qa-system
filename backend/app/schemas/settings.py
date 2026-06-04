from pydantic import BaseModel


class RuntimeSettings(BaseModel):
    app_name: str
    environment: str
    ai_provider: str
    ai_base_url_configured: bool
    ai_api_key_configured: bool
    chat_model: str
    chat_base_url_configured: bool
    chat_api_key_configured: bool
    embedding_provider: str
    embedding_model: str
    embedding_base_url_configured: bool
    embedding_api_key_configured: bool
    chroma_persist_dir: str
    mysql_connected: bool
    redis_connected: bool
