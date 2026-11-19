import redis

from .config import settings


def _normalize_url(url: str) -> str:
    # Upstash 只接受 TLS 连接，集成注入的 redis:// 需要升级为 rediss://
    if url.startswith("redis://") and "upstash.io" in url:
        return "rediss://" + url[len("redis://") :]
    return url


pool = redis.ConnectionPool.from_url(_normalize_url(settings.redis_url), decode_responses=True)
redis_client: redis.Redis = redis.Redis(connection_pool=pool)
