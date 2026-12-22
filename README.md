# flash-cards

A full-stack flash card progressive web app (PWA), deployed on Railway.

> **Status:** early setup. The API skeleton exists; there are no flash card features yet. The plan is in `specs/repo-setup.md`, tracked as GitHub issues.

## What it will be

An installable, offline-first flash card app. Later features (each with its own spec) include user accounts with first-party cookie sessions, offline data storage with sync, and the flash card domain itself (decks, cards, review scheduling).

## Getting started

Requires Node 26 (`.node-version`), [pnpm](https://pnpm.io/installation), [uv](https://docs.astral.sh/uv/) and [prek](https://prek.j178.dev/).

```sh
pnpm install
uv sync
prek install   # git hooks

cp apps/api/.env.example apps/api/.env
pnpm nx serve api   # http://127.0.0.1:8000/api/health
```

Check the API with `pnpm nx run-many -t lint typecheck test -p api`. Each target wraps a plain command in `apps/api/project.json` that also works without Nx, for example `cd apps/api && uv run pytest`.

## Architecture

TBD
