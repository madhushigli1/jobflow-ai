from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app import rate_limit
from app.config import Settings, get_settings
from app.db import get_session
from app.models import User
from app.security import read_session_token

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_redis(request: Request) -> Redis:
    return request.app.state.redis


RedisDep = Annotated[Redis, Depends(get_redis)]


async def get_current_user(request: Request, session: SessionDep, settings: SettingsDep) -> User:
    token = request.cookies.get(settings.cookie_name)
    user_id = read_session_token(token) if token else None
    user = await session.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in")
    request.state.user_id = str(user.id)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def enforce(redis: Redis, key: str, limit: int, window_seconds: int) -> None:
    result = await rate_limit.hit(redis, key, limit, window_seconds)
    if not result.allowed:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many requests, try again later",
            headers={"Retry-After": str(result.retry_after)},
        )


async def limit_auth(request: Request, redis: RedisDep, settings: SettingsDep) -> None:
    await enforce(redis, f"auth:{client_ip(request)}", settings.auth_attempts_per_minute, 60)


async def limit_ai(user: CurrentUser, redis: RedisDep, settings: SettingsDep) -> None:
    await enforce(redis, f"ai:{user.id}", settings.ai_requests_per_hour, 3600)
