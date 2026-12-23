from typing import Annotated, ClassVar

from fastapi import Depends, Request
from pydantic import SecretStr
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    # Migrations can only alter or drop a constraint reliably if its name is predictable.
    metadata: ClassVar[MetaData] = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def create_database_engine(url: SecretStr) -> AsyncEngine:
    return create_async_engine(url.get_secret_value(), pool_pre_ping=True)


def get_session_factory(request: Request) -> async_sessionmaker[AsyncSession]:
    # Starlette types `app.state` attributes as Any.
    return request.app.state.session_factory  # pyright: ignore[reportAny]


SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
