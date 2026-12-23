import asyncio
from typing import Literal

import structlog
from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from structlog.stdlib import BoundLogger

from flashcards_api.database import SessionFactory

DATABASE_TIMEOUT_SECONDS = 2

logger: BoundLogger = structlog.stdlib.get_logger(__name__)
router = APIRouter()

# The event loop only keeps weak references to tasks.
cancelled_checks: set[asyncio.Task[bool]] = set()


class Healthy(BaseModel):
    status: Literal["ok"] = "ok"
    database: Literal["ok"] = "ok"


class Unhealthy(BaseModel):
    status: Literal["unhealthy"] = "unhealthy"
    database: Literal["unreachable"] = "unreachable"


async def can_query_database(session_factory: async_sessionmaker[AsyncSession]) -> bool:
    try:
        async with session_factory() as session:
            await session.execute(select(1))
    except SQLAlchemyError:
        logger.warning("Database is unreachable", exc_info=True)
        return False
    return True


async def is_database_reachable(session_factory: async_sessionmaker[AsyncSession]) -> bool:
    check = asyncio.create_task(can_query_database(session_factory))
    finished, _ = await asyncio.wait({check}, timeout=DATABASE_TIMEOUT_SECONDS)
    if finished:
        return check.result()

    logger.warning("Database did not answer in time")
    # psycopg can take 10 seconds to abandon a query, too long for the response to wait.
    check.cancel()
    cancelled_checks.add(check)
    check.add_done_callback(cancelled_checks.discard)
    return False


@router.get(
    "/health",
    response_model=Healthy,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": Unhealthy}},
)
async def get_health(session_factory: SessionFactory) -> Healthy | Response:
    if await is_database_reachable(session_factory):
        return Healthy()
    return Response(
        Unhealthy().model_dump_json(),
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        media_type="application/json",
    )
