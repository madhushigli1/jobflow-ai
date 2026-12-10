from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from redis.asyncio import Redis

from app.config import get_settings
from app.db import engine
from app.observability import (
    RequestContextMiddleware,
    configure_logging,
    init_sentry,
    init_tracing,
)
from app.routers import ai, applications, auth, jobs, profile
from app.services.ai.claude import AiService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
    app.state.ai = AiService(settings)
    structlog.get_logger().info(
        "app.started", environment=settings.environment, ai_enabled=settings.ai_enabled
    )
    yield
    await app.state.ai.close()
    await app.state.redis.aclose()
    await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    init_sentry()

    app = FastAPI(
        title="JobFlow AI API",
        version="1.0.0",
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)

    for router in (auth.router, jobs.router, applications.router, profile.router, ai.router):
        app.include_router(router)
    app.include_router(profile.health)

    Instrumentator(excluded_handlers=["/healthz", "/readyz", "/metrics"]).instrument(app).expose(
        app, include_in_schema=False
    )
    init_tracing(app, engine)
    return app


app = create_app()
