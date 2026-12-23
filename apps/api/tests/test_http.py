import time
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager

import pytest
from fastapi import FastAPI
from httpx2 import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from flashcards_api.database import get_session_factory
from flashcards_api.main import create_app
from flashcards_api.settings import Settings

from .frozen_postgres import postgres_that_freezes_after_connecting, postgres_that_never_accepts

UNREACHABLE_DATABASE_URL = SecretStr("postgresql://user:pass@127.0.0.1:1/flashcards_test")


def client_for(app: FastAPI) -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app), base_url="http://test")


@pytest.fixture
async def client(
    settings: Settings, session_factory: async_sessionmaker[AsyncSession]
) -> AsyncIterator[AsyncClient]:
    app = create_app(settings)
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    async with client_for(app) as client:
        yield client


@pytest.fixture
async def client_without_database() -> AsyncIterator[AsyncClient]:
    app = create_app(Settings(environment="ci", database_url=UNREACHABLE_DATABASE_URL))
    async with client_for(app) as client:
        yield client


async def test_health_reports_reachable_database(client: AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_health_is_unhealthy_when_database_is_down(
    client_without_database: AsyncClient,
) -> None:
    response = await client_without_database.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy", "database": "unreachable"}


@pytest.mark.parametrize(
    "frozen_postgres", [postgres_that_never_accepts, postgres_that_freezes_after_connecting]
)
async def test_health_answers_quickly_when_database_is_frozen(
    frozen_postgres: Callable[[], AbstractAsyncContextManager[int]],
) -> None:
    async with frozen_postgres() as port:
        url = SecretStr(f"postgresql://user:pass@127.0.0.1:{port}/flashcards_test")
        async with client_for(create_app(Settings(environment="ci", database_url=url))) as client:
            started_at = time.monotonic()
            response = await client.get("/api/health")
            elapsed_seconds = time.monotonic() - started_at

    assert response.status_code == 503
    assert elapsed_seconds < 4


@pytest.mark.parametrize("page", ["docs", "redoc", "openapi.json"])
async def test_api_documentation_is_served_only_under_api_prefix(
    client_without_database: AsyncClient, page: str
) -> None:
    assert (await client_without_database.get(f"/api/{page}")).status_code == 200
    assert (await client_without_database.get(f"/{page}")).status_code == 404
