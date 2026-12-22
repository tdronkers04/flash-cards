from fastapi import APIRouter, FastAPI

from flashcards_api import health
from flashcards_api.json_logging import configure_json_logging
from flashcards_api.settings import Settings

API_PREFIX = "/api"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    configure_json_logging(settings.environment)

    app = FastAPI(
        title="Flash Cards API",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=f"{API_PREFIX}/redoc",
    )

    api_router = APIRouter(prefix=API_PREFIX)
    api_router.include_router(health.router)
    app.include_router(api_router)

    return app
