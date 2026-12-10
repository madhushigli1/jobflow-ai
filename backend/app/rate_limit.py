import time
from dataclasses import dataclass

import structlog
from redis.asyncio import Redis
from redis.exceptions import RedisError

log = structlog.get_logger()


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    remaining: int
    retry_after: int


async def hit(redis: Redis, key: str, limit: int, window_seconds: int) -> RateLimitResult:
    window = int(time.time()) // window_seconds
    bucket = f"ratelimit:{key}:{window}"
    retry_after = window_seconds - int(time.time()) % window_seconds
    try:
        async with redis.pipeline(transaction=True) as pipe:
            pipe.incr(bucket)
            pipe.expire(bucket, window_seconds)
            count, _ = await pipe.execute()
    except RedisError as exc:
        log.warning("rate_limit.redis_unavailable", key=key, error=str(exc))
        return RateLimitResult(allowed=True, remaining=limit, retry_after=0)
    return RateLimitResult(
        allowed=count <= limit, remaining=max(limit - count, 0), retry_after=retry_after
    )
