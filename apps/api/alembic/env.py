import asyncio

from alembic import context
from sqlalchemy.engine import Connection

from flashcards_api.database import Base, create_database_engine
from flashcards_api.json_logging import configure_json_logging
from flashcards_api.settings import Settings


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online(settings: Settings) -> None:
    engine = create_database_engine(settings.database_url)
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations)
    await engine.dispose()


def print_migration_sql(settings: Settings) -> None:
    context.configure(
        url=settings.database_url.get_secret_value(),
        target_metadata=Base.metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


settings = Settings()
configure_json_logging(settings.environment)
if context.is_offline_mode():
    print_migration_sql(settings)
else:
    asyncio.run(run_migrations_online(settings))
