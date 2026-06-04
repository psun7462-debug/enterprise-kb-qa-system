from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import settings
from app.core.deps import CurrentUser, DbSession
from app.core.redis import get_redis_client
from app.schemas.settings import RuntimeSettings

router = APIRouter()


@router.get("/runtime", response_model=RuntimeSettings)
def runtime_settings(current_user: CurrentUser, db: DbSession) -> RuntimeSettings:
    mysql_connected = False
    try:
        db.execute(text("SELECT 1"))
        mysql_connected = True
    except Exception:
        mysql_connected = False

    redis_connected = get_redis_client() is not None
    return RuntimeSettings(
        app_name=settings.app_name,
        environment=settings.environment,
        ai_provider=settings.ai_provider,
        ai_base_url_configured=bool(settings.ai_base_url),
        ai_api_key_configured=bool(settings.ai_api_key),
        chat_model=settings.chat_model,
        chat_base_url_configured=bool(settings.effective_chat_base_url),
        chat_api_key_configured=bool(settings.effective_chat_api_key),
        embedding_provider=settings.embedding_provider,
        embedding_model=settings.embedding_model,
        embedding_base_url_configured=settings.embedding_provider.lower() == "local" or bool(settings.effective_embedding_base_url),
        embedding_api_key_configured=settings.embedding_provider.lower() == "local" or bool(settings.effective_embedding_api_key),
        chroma_persist_dir=str(settings.chroma_path),
        mysql_connected=mysql_connected,
        redis_connected=redis_connected,
    )
