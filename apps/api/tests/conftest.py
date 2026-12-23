import os
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from flashcards_api.settings import Settings

from .disposable_database import parse_disposable_url, recreate_database, rolled_back_sessions

API_ROOT = Path(__file__).parent.parent
DEFAULT_TEST_DATABASE_URL = "postgresql://flashcards:flashcards@127.0.0.1:5432/flashcards_test"


@pytest.fixture(autouse=True)
def isolate_from_developer_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    monkeypatch.chdir(tmp_path)


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(toml_file=API_ROOT / "pyproject.toml")


@pytest.fixture(scope="session")
def migrated_database_url(alembic_config: Config, tmp_path_factory: pytest.TempPathFactory) -> str:
    url = parse_disposable_url(os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL))
    recreate_database(url)
    rendered_url = url.render_as_string(hide_password=False)
    with pytest.MonkeyPatch.context() as environment:
        environment.chdir(tmp_path_factory.mktemp("migrations"))
        environment.setenv("ENVIRONMENT", "ci")
        environment.setenv("DATABASE_URL", rendered_url)
        command.upgrade(alembic_config, "head")
    return rendered_url


@pytest.fixture
def settings(migrated_database_url: str) -> Settings:
    return Settings(environment="ci", database_url=SecretStr(migrated_database_url))


@pytest.fixture
async def engine(migrated_database_url: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(migrated_database_url, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest.fixture
async def session_factory(
    engine: AsyncEngine,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    async with rolled_back_sessions(engine) as session_factory:
        yield session_factory
