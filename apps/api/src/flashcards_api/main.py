from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker

from flashcards_api import health
from flashcards_api.database import create_database_engine
from flashcards_api.json_logging import configure_json_logging
from flashcards_api.settings import Settings

API_PREFIX = "/api"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    configure_json_logging(settings.environment)

    engine = create_database_engine(settings.database_url)

    @asynccontextmanager
    async def close_database_connections_on_shutdown(_app: FastAPI) -> AsyncGenerator[None]:
        yield
        await engine.dispose()

    app = FastAPI(
        title="Flash Cards API",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=f"{API_PREFIX}/redoc",
        lifespan=close_database_connections_on_shutdown,
    )
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)

    api_router = APIRouter(prefix=API_PREFIX)
    api_router.include_router(health.router)
    app.include_router(api_router)

    return app
