# flash-cards

A full-stack flash card progressive web app (PWA), deployed on Railway.

> **Status:** pre-implementation. The repository holds the repo-setup spec and agent docs; no application code exists yet. Work is tracked as GitHub issues, starting with #11.

## What it will be

An installable, offline-first flash card app. Later features (each with its own spec) include user accounts with first-party cookie sessions, offline data storage with sync, and the flash card domain itself (decks, cards, review scheduling).

## Architecture

- **Monorepo** with two self-contained projects. Each has its own toolchain, lockfile and Dockerfile, and neither needs the other to install, test or build.
  - `backend`: Python 3.13, uv, FastAPI, SQLAlchemy 2 + psycopg 3, Alembic migrations, ruff, pyright, pytest.
  - `frontend`: Vite + React + strict TypeScript (no SSR), pnpm via corepack, Node 26, TanStack Query, Vite PWA plugin (Workbox), Biome, Vitest, Playwright.
- **Single origin.** The frontend service serves the SPA with Caddy and reverse-proxies `/api/*` to the backend over Railway's private network. The backend has no public domain, so no CORS is needed and cookie sessions work in all browsers, including Safari.
- **Generated API client.** A typed TypeScript client is generated from the backend's OpenAPI schema and committed. CI fails if it is stale.
- **Railway as code.** The Railway project (backend, frontend, managed Postgres, a single `production` environment, health check, pre-deploy migrations) is defined in Railway's TypeScript infrastructure-as-code format. It does not use the legacy JSON/TOML config files, which Railway stopped reading on 2026-12-01. A human applies the definition. Secrets live only in Railway, because this repo is public.

## Local development (planned)

- A root task runner handles starting the database, running both apps, testing, linting and regenerating the API client. Running it with no arguments lists all tasks.
- Docker Compose runs Postgres only. The backend and frontend run natively with hot reload, and the Vite dev server proxies `/api`, the same way production does.
- Each project has a `.env.example`. Real `.env` files are git-ignored.

## CI/CD (planned)

- One GitHub Actions workflow runs on every PR and push. A path filter skips the backend, frontend and API client jobs when their area is unchanged.
- A smoke test builds both images, starts them with Postgres and tests the deployed HTTP surface: health through the proxy, SPA deep links, cache headers and the PWA manifest.
- Railway deploys `main` through its GitHub integration once CI passes.
- `main` is protected: changes land by PR only, with no required approvals. Dependabot opens weekly grouped update PRs. There are no local git hooks.

## Roadmap

| Issue | Ticket |
|---|---|
| #11 | Backend service with database-backed health endpoint |
| #2 | Frontend shell served by Caddy with `/api` proxy |
| #3 | CI workflow with deployed-surface smoke test |
| #4 | Installable PWA shell with reliable service worker updates |
| #5 | Generated API client used by the UI, with CI staleness check |
| #6 | Dependabot weekly grouped updates |
| #7 | Make CI a required status check on `main` (human) |
| #8 | Railway project defined as code |
| #9 | Apply Railway definition and first deploy (human) |
| #10 | Three ADRs, README and agent instructions |

## Docs

- Spec: [`specs/repo-setup.md`](specs/repo-setup.md)
- Agent conventions: [`CLAUDE.md`](CLAUDE.md) and [`docs/agents/`](docs/agents/)
- ADRs will live in `docs/adr/` (see #10)
