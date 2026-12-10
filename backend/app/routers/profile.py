from fastapi import APIRouter
from sqlalchemy import text

from app.deps import CurrentUser, RedisDep, SessionDep
from app.schemas import AnalyticsOut, UserOut, UserUpdate
from app.services import analytics
from app.services.serializers import user_out

router = APIRouter(tags=["profile"])


@router.get("/api/users/me", response_model=UserOut)
async def get_profile(user: CurrentUser) -> UserOut:
    return user_out(user)


@router.patch("/api/users/me", response_model=UserOut)
async def update_profile(payload: UserUpdate, user: CurrentUser, session: SessionDep) -> UserOut:
    for field, value in payload.model_dump(exclude_unset=True).items():
        if isinstance(value, list):
            value = list(dict.fromkeys(item.strip() for item in value if item.strip()))
        elif isinstance(value, str):
            value = value.strip()
        setattr(user, field, value)
    await session.commit()
    return user_out(user)


@router.get("/api/analytics/summary", response_model=AnalyticsOut)
async def get_analytics(user: CurrentUser, session: SessionDep) -> AnalyticsOut:
    return await analytics.summary(session, user)


health = APIRouter(tags=["health"])


@health.get("/healthz")
async def liveness() -> dict[str, str]:
    return {"status": "ok"}


@health.get("/readyz")
async def readiness(session: SessionDep, redis: RedisDep) -> dict[str, str]:
    await session.execute(text("SELECT 1"))
    await redis.ping()
    return {"status": "ready"}
