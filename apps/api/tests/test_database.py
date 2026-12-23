import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import String, column, select, table, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from .disposable_database import parse_disposable_url, rolled_back_sessions


async def test_schema_is_built_by_running_every_migration(
    session_factory: async_sessionmaker[AsyncSession], alembic_config: Config
) -> None:
    version_num = column("version_num", String)
    async with session_factory() as session:
        revision = await session.scalar(select(version_num).select_from(table("alembic_version")))

    assert revision is not None
    assert revision == ScriptDirectory.from_config(alembic_config).get_current_head()


async def test_committed_changes_are_rolled_back_after_each_test(engine: AsyncEngine) -> None:
    async with rolled_back_sessions(engine) as first_test, first_test() as session:
        await session.execute(text("CREATE TABLE leftovers (id int)"))
        await session.commit()
        assert await session.scalar(text("SELECT to_regclass('leftovers')")) == "leftovers"

    async with rolled_back_sessions(engine) as second_test, second_test() as session:
        assert await session.scalar(text("SELECT to_regclass('leftovers')")) is None


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://user:pass@db.example.com/flashcards_test",
        "postgresql://user:pass@localhost/flashcards_test?host=db.example.com",
        "postgresql:///flashcards_test",
        "postgresql://user:pass@localhost/flashcards",
    ],
)
def test_suite_refuses_databases_that_are_not_disposable(url: str) -> None:
    with pytest.raises(ValueError, match=r"^Tests "):
        parse_disposable_url(url)
