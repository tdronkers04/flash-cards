# Async SQLAlchemy 2.0 with the psycopg 3 driver

The API uses SQLAlchemy 2.0's `AsyncSession` over psycopg 3 (`postgresql+psycopg://`) with `async def` endpoints, and Alembic uses the async `env.py` template. We chose async because it is idiomatic FastAPI and a learning goal of this project. We chose psycopg 3 over asyncpg because it supports both sync and async, so scripts and tooling can use the same driver.

## Consequences

- Relationships must be eager-loaded (`selectinload`/`joinedload`), because implicit lazy loading raises `MissingGreenlet`.
- Sync-only database libraries must not be called from async endpoints, because they would block the event loop.
