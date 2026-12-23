from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import psycopg
from psycopg import sql
from sqlalchemy import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

LOCAL_HOSTS = {"127.0.0.1", "localhost"}


def parse_disposable_url(value: str) -> URL:
    url = make_url(value).set(drivername="postgresql+psycopg")
    # Query parameters such as `?host=` override the host that was just checked.
    if url.host not in LOCAL_HOSTS or url.query:
        raise ValueError("Tests only run against a local database, without URL query parameters")
    if not (url.database or "").endswith("_test"):
        raise ValueError("Tests drop their database, so its name must end in _test")
    return url


def recreate_database(url: URL) -> None:
    assert url.database is not None
    name = sql.Identifier(url.database)
    server_url = url.set(drivername="postgresql", database="postgres")
    with psycopg.connect(
        server_url.render_as_string(hide_password=False), autocommit=True
    ) as connection:
        connection.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
        connection.execute(sql.SQL("CREATE DATABASE {}").format(name))


@asynccontextmanager
async def rolled_back_sessions(
    engine: AsyncEngine,
) -> AsyncGenerator[async_sessionmaker[AsyncSession]]:
    async with engine.connect() as connection, connection.begin() as transaction:
        yield async_sessionmaker(
            connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        await transaction.rollback()
