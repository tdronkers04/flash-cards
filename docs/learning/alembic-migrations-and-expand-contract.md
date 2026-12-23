# Alembic Migrations and Expand/Contract

## What a migration is

Your models describe the schema you **want**. The database has the schema it **has**. A migration is a versioned script that moves a database from one version to the next, so every laptop, CI run and Railway environment gets there by the same steps.

Each file in `apps/api/alembic/versions/` names itself (`revision`) and its parent (`down_revision`), forming a linked list. The database stores its current position in a one-row table, `alembic_version`. `alembic upgrade head` runs whatever comes after that position, so running it twice is safe.

Our first migration, `baseline`, is empty. It proves the whole path works before there are any tables.

| Command (from `apps/api`)                       | What it does                                           |
| ----------------------------------------------- | ------------------------------------------------------ |
| `uv run alembic upgrade head`                   | Applies pending migrations (`pnpm nx run api:migrate`) |
| `uv run alembic revision --autogenerate -m "…"` | Compares models with the database and drafts a file    |
| `uv run alembic current`                        | Shows the database's position                          |
| `uv run alembic upgrade head --sql`             | Prints the SQL without running it                      |

Use the full `nx run api:migrate` form. `nx migrate` is a built-in Nx command that upgrades Nx packages, so `nx migrate api` never reaches our target.

### Autogenerate writes a draft

It compares `Base.metadata` with a live database. It can't see intent: a renamed column looks like one column dropped and another added, which **loses the data**. Always read the file. It also only sees models that have been imported, so `alembic/env.py` must import every module that defines one.

`Base` sets a **naming convention** for constraints. Without it Postgres picks the names, and a later migration that drops a constraint has to guess.

### Why `env.py` is async

Alembic's own code is synchronous, but our driver setup is async (ADR-0002). `connection.run_sync(run_migrations)` bridges the two: it runs sync code on top of an async connection. `env.py` reads the same `Settings` as the API, so there is one source for the database URL.

## Expand/contract

On Railway, migrations run **before** the new version starts, while the old version is still serving traffic. For a while, old code runs against the new schema. Renaming `decks.name` to `decks.title` in one step breaks every old request that reads `name`.

Split the change so each deploy works with the code before and after it:

1. **Expand:** add `title` as nullable. The new code writes both columns and still reads `name`.
2. **Backfill:** copy `name` into `title` for existing rows, in batches if the table is large.
3. **Switch:** deploy code that reads `title` but still writes both.
4. **Contract:** stop writing `name`, and in a **later** deploy, drop it.

| Safe in one step                             | Needs expand/contract                     |
| -------------------------------------------- | ----------------------------------------- |
| Add a table                                  | Rename or drop a column or table          |
| Add a nullable column, or one with a default | Add a `NOT NULL` column without a default |
| Add an index with `CONCURRENTLY`             | Change a column to a narrower type        |

Locks matter too. A plain `CREATE INDEX` blocks writes to the table until it finishes. `CONCURRENTLY` doesn't, but can't run inside a transaction, so it needs Alembic's `autocommit_block()`.

### Rolling back

Alembic has `downgrade`, but in production you normally **roll forward** with a new migration. A downgrade that drops a column can't bring back the data written to it. Expand/contract helps here as well: because the old code still works with the new schema, you can redeploy the old version without touching the database.

## Testing against real Postgres

`tests/conftest.py` drops and recreates `flashcards_test`, then runs every migration. Building tables with `Base.metadata.create_all()` would be quicker to write, but the tests would pass even with a missing or broken migration.

Each test then runs in a transaction that is rolled back:

- Every session joins an outer transaction with `join_transaction_mode="create_savepoint"`, so `session.commit()` in your code only releases a **savepoint**. Rolling back the outer transaction undoes everything.
- Postgres DDL is transactional, so even a `CREATE TABLE` is undone. MySQL can't do this.
- Sequences aren't rolled back, so never assert on a specific generated ID.

This rollback is separate from `alembic downgrade`, and exists only in test code. Because the suite drops a database, it refuses any URL that isn't on a local host with a name ending in `_test`, and it ignores `DATABASE_URL`.

## Health checks

`/api/health` runs `SELECT 1` with a two-second limit, and returns 503 if it fails. The time limit matters: a database that accepts connections but never answers would otherwise hang the health check too.

**Cancelling isn't the same as stopping.** `asyncio.timeout()` cancels the work, then waits for its cleanup. When a query is in flight, psycopg's cleanup politely asks Postgres to stop it, which can take 10 more seconds if Postgres is frozen. So the check runs in its own task, and `asyncio.wait(..., timeout=2)` returns at the deadline while the cleanup finishes in the background. That task needs its own session, because a session can't be shared by two tasks at once.

The engine connects on first use, so the API starts without a database and can report the problem itself.

## Key takeaways

1. **Migrations are the schema's history.** Once one has run in production, add a new one and don't edit it.
2. **Autogenerate drafts, you review.** Look for drops that should be renames.
3. **Old code meets new schema on every deploy.** Expand first, contract later.
4. **Build the test schema with migrations**, so the tests cover them.
5. **Put a time limit on health checks.**

## Mini-quiz

1. How does Alembic know which migrations to run?
2. You rename a model attribute and autogenerate a migration. What's the danger?
3. Why can't you rename a column in a single deploy?
4. A test calls `session.commit()`. Why is the row gone in the next test?
5. What would `create_all()` hide in the test suite?
6. Why does redeploying the old version work after an expand step, but not after a contract step?

<details>
<summary>Answers</summary>

1. It reads the current revision from the `alembic_version` table and follows the `down_revision` links to `head`.
2. It produces a drop and an add, which deletes the column's data. Use `op.alter_column(..., new_column_name=...)`, or expand/contract in production.
3. The old version is still serving requests when the migration runs, and it reads the old name.
4. The commit only released a savepoint inside an outer transaction, which the fixture rolled back.
5. Missing or broken migrations. The tables would come from the models, so tests could pass while `alembic upgrade head` fails in production.
6. Expanding only adds things, so the old code still finds what it needs. Contracting removes the column the old code reads.

</details>
