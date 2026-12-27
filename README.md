# flash-cards

A full-stack flash card progressive web app (PWA), deployed on Railway.

> **Status:** early setup. The API and web skeletons exist; there are no flash card features yet. The plan is in `specs/repo-setup.md`, tracked as GitHub issues.

## What it will be

An installable, offline-first flash card app. Later features (each with its own spec) include user accounts with first-party cookie sessions, offline data storage with sync, and the flash card domain itself (decks, cards, review scheduling).

## Getting started

Requires Node 26 (`.node-version`), [pnpm](https://pnpm.io/installation), [uv](https://docs.astral.sh/uv/), [prek](https://prek.j178.dev/) and Docker.

```sh
pnpm install
uv sync
prek install   # git hooks

cp apps/api/.env.example apps/api/.env
docker compose up -d --wait   # Postgres
pnpm nx run api:migrate
pnpm nx run-many -t serve   # app on http://localhost:5173, API on http://127.0.0.1:8000
```

Vite's dev server forwards `/api` to the API, so http://localhost:5173/api/health works too.

Check everything with `pnpm nx run-many -t lint typecheck test build`. The web targets are inferred from its config files; `pnpm nx show project web` lists them.

Check only the API with `pnpm nx run-many -t lint typecheck test -p api`. Each target wraps a plain command in `apps/api/project.json` that also works without Nx, for example `cd apps/api && uv run pytest`.

The API tests need the Compose Postgres running. They drop and recreate their own `flashcards_test` database on every run and never touch `flashcards`. Set `TEST_DATABASE_URL` in your shell (not in `.env`) to use another local server.

After changing a model, create a migration with `cd apps/api && uv run alembic revision --autogenerate -m "add decks"`, then review the generated file.

## Architecture

TBD
