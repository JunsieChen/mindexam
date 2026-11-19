import redis

from .config import settings

pool = redis.ConnectionPool.from_url(settings.redis_url, decode_responses=True)
redis_client: redis.Redis = redis.Redis(connection_pool=pool)
