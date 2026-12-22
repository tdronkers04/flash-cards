# SQLAlchemy and Database Drivers

## The stack, bottom to top

When Python code asks Postgres for data, there are three layers:

```
Your FastAPI code        "give me deck 42 with its cards"
        │
SQLAlchemy ORM           turns Python objects and queries into SQL text
        │
SQLAlchemy Core          builds SQL, manages connection pools and transactions
        │
Driver (psycopg 3)       speaks Postgres's network protocol over TCP
        │
Postgres server          runs the SQL and sends back rows
```

Each layer only knows about the one below it.

## What a database driver is

Postgres doesn't understand Python. It listens on a TCP port (5432) and speaks its own binary **wire protocol**: "here's a query", "here are rows", "here's an error". A **driver** is a library that speaks that protocol on Python's behalf. It:

- opens the connection and handles authentication and TLS,
- sends SQL text plus **parameters** separately, which is what prevents SQL injection,
- converts Postgres types into Python types (`timestamptz` → `datetime`, `uuid` → `UUID`, `jsonb` → `dict`),
- reports errors as Python exceptions.

Python defines a standard driver interface called **DB-API 2.0** (PEP 249): `connect()`, `cursor()`, `execute()`, `fetchall()`, `commit()`. Every database has its own drivers that implement it. Drivers are the Python equivalent of `pg` in Node.

You could use a driver on its own:

```python
import psycopg

with psycopg.connect("postgresql://localhost/flashcards") as conn:
    rows = conn.execute("SELECT id, name FROM decks WHERE owner_id = %s", (user_id,)).fetchall()
```

That works, but you write every SQL string by hand and get back plain tuples.

### Postgres drivers you'll see named

| Driver                            | Notes                                                                                                    |
| --------------------------------- | -------------------------------------------------------------------------------------------------------- |
| **psycopg2**                      | The classic driver, used for about 15 years. Sync only. Still everywhere in tutorials.                   |
| **psycopg 3** (package `psycopg`) | Its modern successor. Supports **both sync and async**, server-side parameter binding and better typing. |
| **asyncpg**                       | Async only and very fast, but it uses its own non-DB-API interface.                                      |

SQLAlchemy picks the driver from the URL scheme: `postgresql+psycopg://...` uses psycopg 3, and `postgresql+asyncpg://...` uses asyncpg.

## What SQLAlchemy adds

SQLAlchemy has two layers, and both sit on top of the driver.

**Core** is a SQL toolkit. You describe tables in Python and build queries as objects, and it generates the right SQL for the database. It also owns the **engine** (a connection _pool_, so each request doesn't open a new TCP connection) and transactions.

**ORM** (Object-Relational Mapper) maps classes to tables and objects to rows:

```python
class Deck(Base):
    __tablename__ = "decks"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    cards: Mapped[list["Card"]] = relationship(back_populates="deck")

deck = await session.get(Deck, 42)
deck.name = "Spanish verbs"
await session.commit()   # SQLAlchemy works out the UPDATE statement
```

The **Session** is a unit of work. It tracks which objects you loaded and changed, then flushes them as SQL inside one transaction when you commit.

**Alembic**, from the same authors, handles **migrations**: versioned scripts that change the schema (`ALTER TABLE …`) so production and your laptop stay in sync.

## Sync vs async, and why the driver matters

FastAPI runs on an **event loop**. In an `async def` endpoint, `await` hands control back to the loop while waiting on I/O, so one process can serve many requests concurrently.

- **Async stack:** `async def` endpoint → `AsyncSession` → an async driver (psycopg 3 or asyncpg). Waiting on Postgres doesn't block other requests.
- **Sync stack:** `def` endpoint → `Session` → a sync driver. FastAPI runs sync endpoints in a **threadpool**, so it still serves concurrent requests, just with threads instead of the event loop.

The trap: calling a **sync** driver from an **async** endpoint blocks the whole event loop, so every other request freezes until the query returns.

The async-specific gotcha: in sync SQLAlchemy, `deck.cards` silently runs a query the first time you access it (**lazy loading**). Async can't do I/O behind a plain attribute access, so it raises `MissingGreenlet`. You load relationships up front instead with `selectinload(Deck.cards)`, which also prevents the classic **N+1 query** problem.

## Key takeaways

1. **The driver speaks the database's wire protocol, and SQLAlchemy speaks Python.** SQLAlchemy always needs a driver underneath.
2. **Core = SQL toolkit plus connection pool. ORM = classes ↔ tables plus a Session (unit of work).**
3. **Parameters are sent separately from SQL text.** Never format user input into SQL strings.
4. **Async all the way down, or not at all.** A sync driver inside `async def` blocks the event loop.
5. **Async forbids implicit lazy loading.** Eager-load relationships explicitly.

## Mini-quiz

1. What does a database driver do that SQLAlchemy doesn't?
2. What's the difference between the SQLAlchemy engine and a Session?
3. Why is `conn.execute("... WHERE id = %s", (user_id,))` safe, but `conn.execute(f"... WHERE id = {user_id}")` isn't?
4. An `async def` endpoint uses `psycopg2`, and under load all requests slow down together. Why?
5. You access `deck.cards` in async code and get `MissingGreenlet`. What happened, and what's the fix?

<details>
<summary>Answers</summary>

1. It implements Postgres's network protocol: connecting, authenticating, sending queries and parameters, and converting result types. SQLAlchemy generates SQL and manages pooling and transactions, then delegates the actual I/O to the driver.
2. The engine is long-lived, one per app. It owns the connection pool. A Session is short-lived, typically one per request. It tracks loaded and changed objects and wraps a transaction.
3. In the first, the driver sends the value separately from the SQL, so it can never be interpreted as SQL. In the second, the value is pasted into the SQL text, so input like `1; DROP TABLE decks` becomes SQL injection.
4. `psycopg2` is synchronous, so each query blocks the event loop thread, and no other request can make progress while it waits.
5. The relationship wasn't loaded, and async SQLAlchemy can't lazily run a query on attribute access. Eager-load it, for example with `select(Deck).options(selectinload(Deck.cards))`.

</details>
