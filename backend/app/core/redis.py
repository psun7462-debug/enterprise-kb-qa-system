from functools import lru_cache

from redis import Redis
from redis.exceptions import RedisError

from app.core.config import settings


@lru_cache
def get_redis_client() -> Redis | None:
    if not settings.redis_url:
        return None
    try:
        client = Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=settings.redis_connect_timeout_seconds,
            socket_timeout=settings.redis_connect_timeout_seconds,
        )
        client.ping()
        return client
    except RedisError:
        return None


def add_token_to_blocklist(jti: str, expires_in_seconds: int) -> bool:
    client = get_redis_client()
    if not client:
        return False
    client.setex(f"jwt:blocklist:{jti}", expires_in_seconds, "1")
    return True


def is_token_blocked(jti: str) -> bool:
    client = get_redis_client()
    if not client:
        return False
    return client.exists(f"jwt:blocklist:{jti}") == 1
