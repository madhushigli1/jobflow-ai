import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://jobflow:jobflow@localhost:5432/jobflow_test"
)
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/1")
os.environ["ENVIRONMENT"] = "test"
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["LOG_LEVEL"] = "WARNING"

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.db import SessionLocal
from app.main import app
from app.seed.loader import load_catalog

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> Iterator[None]:
    config = Config(str(BACKEND / "alembic.ini"))
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield


@pytest.fixture(scope="session", autouse=True)
async def catalog(migrated_database: None) -> None:
    async with SessionLocal() as session:
        await load_catalog(session)


@pytest.fixture(scope="session")
async def running_app(catalog: None) -> AsyncIterator[None]:
    async with LifespanManager(app):
        yield


@pytest.fixture(autouse=True)
async def clean_state(running_app: None) -> AsyncIterator[None]:
    yield
    async with SessionLocal() as session:
        await session.execute(text("TRUNCATE users, ai_generations CASCADE"))
        await session.commit()
    await app.state.redis.flushdb()


@pytest.fixture
async def client(running_app: None) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        yield http


@pytest.fixture
async def demo_client(client: AsyncClient) -> AsyncClient:
    response = await client.post("/api/auth/demo")
    assert response.status_code == 201
    return client


async def signup(client: AsyncClient, email: str = "madhu@example.com") -> dict:
    response = await client.post(
        "/api/auth/signup",
        json={"email": email, "password": "correct-horse-1", "name": "Madhu"},
    )
    assert response.status_code == 201, response.text
    return response.json()
