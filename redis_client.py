import redis.asyncio as redis
from collections.abc import AsyncGenerator  

REDIS_URL = "redis://localhost:6379"
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    yield redis_client