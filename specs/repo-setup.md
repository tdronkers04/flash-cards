## Problem Statement

The repository is empty apart from agent documentation. I want to build a full-stack flash card progressive web app with a Typescript/ React front end and a Python/FastAPI back end, and deploy it on Railway. Without an agreed repository organization, toolchain and deployment topology, each feature would reinvent those choices, deploys would be fragile, and the app could not be shipped reliably. I need a deployable foundation first: a monorepo where both halves build, are checked in CI, and run on Railway behind a single origin, before any product feature is built.

## Solution

A polyglot monorepo built on each language's native workspace (pnpm for TypeScript, uv for Python), orchestrated by Nx, with an explicit, committed OpenAPI contract between the two halves. On Railway, a public Caddy `web` service serves the PWA and proxies `/api/*` to a private FastAPI `api` service backed by Postgres. Every Nx target wraps a plain command that also works without Nx.

When this spec is done, the deployed app shows the API's health through a generated, type-safe client, installs as a PWA, and every PR gets CI checks and its own Railway environment. It contains no flash card features.

Background research: `reports/TypeScript Python monorepo practices.md`.

## Repository layout

```
apps/web/              React + Vite PWA                   (@flashcards/web, Nx: web)
apps/api/              FastAPI, uv workspace member        (flashcards-api / flashcards_api, Nx: api)
  src/flashcards_api/
  alembic/
  project.json         hand-written nx:run-commands targets
apps/e2e/              Playwright smoke tests              (Nx: e2e)
libs/api-client/       Orval-generated client              (@flashcards/api-client, Nx: api-client)
openapi.json           committed API contract
pyproject.toml         uv workspace root (one uv.lock, one .venv)
pnpm-workspace.yaml    pnpm workspace + catalogs
nx.json
compose.yaml           Postgres; `prod` profile runs the real images + Caddy
.pre-commit-config.yaml
.github/workflows/ci.yml
.github/dependabot.yml
.python-version  .node-version
```

## Decisions

### Topology and deployment

- **Single origin through a Caddy proxy** ([ADR-0001](../docs/adr/0001-single-origin-via-caddy-proxy.md)). Only `web` has a public domain. `api` is reachable only over Railway's private network.
- **FastAPI owns the `/api` prefix.** Caddy forwards paths unchanged, and the frontend always calls relative `/api/...` URLs.
- **Railway environments:** production, plus a PR environment per pull request (each with its own Postgres).
- **Deploy trigger:** Railway's GitHub integration with "Wait for CI". Each service has a `railway.json` with the Dockerfile builder, a healthcheck and **watch paths**. The watch paths must include shared inputs: the root `uv.lock`/`pyproject.toml` for `api`, and `libs/api-client/**`, `pnpm-lock.yaml` and `pnpm-workspace.yaml` for `web`.
- **Migrations** run as the `api` service's Railway pre-deploy command (`alembic upgrade head`). Migrations must be backward-compatible (expand/contract), because the old version serves traffic while they run.
- **Configuration:** environment variables only. The API validates them at startup with `pydantic-settings`, reads them locally from a gitignored `apps/api/.env` (with a committed `.env.example`), and on Railway gets `DATABASE_URL` as a reference variable (`${{Postgres.DATABASE_URL}}`), with its scheme rewritten to `postgresql+psycopg://`. The frontend has no environment-specific config, so one image serves every environment.

### Toolchain

- **Version pins** use native files: `.python-version` (Python 3.14), `.node-version` (Node 26), `packageManager` in `package.json` (pnpm) and `[tool.uv] required-version`. Dockerfile base-image tags match these pins.
- **TypeScript 6 only.** TS 7 waits until Nx and typescript-eslint support its API.
- **Nx** uses inferred plugins for the TypeScript projects. `apps/api/project.json` is hand-written: `lint`, `format`, `typecheck`, `test`, `serve`, `export-openapi` and `migrate` targets run via `uv run`, with explicit `inputs`/`outputs` and a named `python` input (sources, `pyproject.toml`, `uv.lock`, `.python-version`). No remote cache yet.
- **Project tags:** `lang:ts|py`, `type:app|lib|e2e`. `@nx/enforce-module-boundaries` allows `web` to import only `api-client` from the workspace.
- **Lint and format:** ESLint + Prettier (TS), Ruff (Python).
- **Python type checking:** basedpyright, which is also Zed's default language server, so the editor and CI agree.
- **Git hooks:** prek with fast hooks only (format and lint on staged files, whitespace and merge-marker checks, `uv lock --check`). Type checks and tests run in CI.
- **Dependencies:** Dependabot runs weekly with grouped updates for npm, uv, GitHub Actions and Docker. `nx` and `@nx/*` are ignored by the bot and upgraded with `nx migrate`.

### Backend

- **Async SQLAlchemy 2.0 with psycopg 3** ([ADR-0002](../docs/adr/0002-async-sqlalchemy-with-psycopg3.md)), with Alembic using the async template.
- **Observability:** JSON logs via `structlog`, each line carrying the request ID that Caddy generates and forwards. `/api/health` checks database connectivity and is Railway's healthcheck. Caddy writes JSON access logs. OpenTelemetry tracing is a follow-up.
- **Tests:** pytest against real Postgres (Compose locally, a GitHub Actions service container in CI). The schema is built by running the Alembic migrations, and each test runs in a transaction that is rolled back.

### API contract

- `export-openapi` writes `openapi.json` from `app.openapi()` without starting a server. `generate_unique_id_function` keeps operation IDs clean, because they become generated names.
- **Orval** generates `libs/api-client` ([ADR-0003](../docs/adr/0003-orval-for-api-client-codegen.md)): an **axios** client (it throws on non-2xx responses, so TanStack Query error states work), **TanStack Query** hooks, **Zod** schemas used for request and form validation only, and **MSW** handlers for tests. Generated output is committed.
- In Nx, `api-client:generate` `dependsOn` `api:export-openapi`, with implicit dependencies so that API changes mark `web` as affected.
- **CI drift check:** regenerate `openapi.json` and the client, then `git diff --exit-code`.
- **Additive-only API changes** ([ADR-0005](../docs/adr/0005-additive-only-api-changes.md)): oasdiff compares the PR's `openapi.json` against `main` and fails on breaking changes unless the PR is labelled `breaking-change`.

### Frontend

- Vite + React + TypeScript, with Vitest + React Testing Library + the generated MSW handlers, and a TanStack Query provider. Vite's dev-server proxy forwards `/api` to the local API, mirroring Caddy.
- **Hand-written service worker** ([ADR-0004](../docs/adr/0004-hand-written-service-worker.md)): `vite-plugin-pwa` in `injectManifest` mode, with `apps/web/src/sw.ts` built on Workbox modules. It precaches the app shell, falls back to `index.html` for navigations, and never caches `/api/*`.
- **Updates prompt the user to reload.** The new worker waits, the app shows a "new version available" prompt, and accepting it sends `skipWaiting` and reloads the page.
- **Caddy caching headers:** immutable caching for hashed assets, and `no-cache` for `sw.js`, `index.html` and the manifest.

### Local development

- **Day to day:** `docker compose up -d` (Postgres only), then `pnpm nx run-many -t serve` (Vite HMR plus `uvicorn --reload`).
- **Prod-like:** `docker compose --profile prod up --build` runs the real Dockerfiles with Caddy, to check the proxy, headers and service worker before deploying.

### CI

A single workflow that runs on every push and PR, with no path filters (so required checks never stay pending):

- `actions/checkout` with `fetch-depth: 0` (and a `filter: blob:none` partial clone), plus `nrwl/nx-set-shas`
- `astral-sh/setup-uv` with caching, `pnpm/action-setup`, `actions/setup-node`
- `pnpm install --frozen-lockfile`, `uv sync --frozen`, `uv lock --check`
- `nx affected -t lint typecheck test build`, with a Postgres service container
- OpenAPI and client drift check, and the oasdiff breaking-change check
- Playwright smoke test against the `prod` Compose profile when `web`, `api` or Docker files are affected

## Implementation plan

Each step is one small, focused PR. Each adds a `docs/learning/` note with a mini-quiz and extends CI with its own checks.

1. **Root toolchain.** Pin files, pnpm workspace + catalogs, uv workspace root, Nx init, ESLint + Prettier base config, prek, `.gitignore`, Dependabot.
   *Done when:* `pnpm install`, `uv sync` and `prek run --all-files` succeed on a clean clone.
2. **API skeleton + CI.** FastAPI app under `/api` with `/api/health`, `pydantic-settings`, `structlog`, Ruff, basedpyright, pytest, and the hand-written `project.json`. Adds the first `ci.yml`.
   *Done when:* `nx run-many -t lint typecheck test -p api` passes locally and in CI.
3. **Database.** Compose Postgres, async SQLAlchemy + psycopg 3, Alembic (async), the DB-aware health check, the rollback-per-test fixture, and a CI Postgres service.
   *Done when:* tests build the schema through migrations and pass, and `/api/health` reports database status.
4. **Web skeleton.** Vite + React + TS, Vitest + RTL, the module-boundary tags and rule, the TanStack Query provider, and the Vite `/api` proxy.
   *Done when:* `web` lint, typecheck, test and build pass, and the dev server proxies `/api/health`.
5. **Contract.** `export-openapi`, Orval config and `libs/api-client`, with web displaying API health through a generated hook. Adds the drift and oasdiff checks to CI.
   *Done when:* changing an API response without regenerating fails CI, and a breaking change without the label fails CI.
6. **PWA.** Manifest and icons, `sw.ts`, and the update prompt.
   *Done when:* the production build is installable, works offline for the app shell, and never caches `/api/*`.
7. **Docker + Caddy.** Multi-stage uv Dockerfile for `api`, Caddy Dockerfile for `web`, the Caddyfile (proxy, caching headers, request IDs, JSON logs), and the `prod` Compose profile.
   *Done when:* `docker compose --profile prod up --build` serves the PWA and `/api/health` through Caddy.
8. **E2E.** Playwright smoke test in `apps/e2e` against the `prod` profile, run in CI.
   *Done when:* CI loads the page through Caddy, gets healthy `/api/health`, and confirms the service worker registered and the manifest is valid.
9. **Railway.** A `railway.json` per service, Postgres with the reference variable, the pre-deploy migration, PR environments and "Wait for CI".
   *Done when:* merging to `main` deploys production, opening a PR creates a working PR environment, and the API has no public domain.
10. **Docs.** README architecture section with a diagram.

## Out of scope

- All flash card features (decks, cards, review scheduling), accounts and sessions, and offline data sync. Each gets its own spec.
- OpenTelemetry tracing (follow-up after real endpoints exist).
- Runtime Zod validation of responses (revisit for offline-sync data read from IndexedDB).
- Remote caching, Nx Cloud, TypeScript 7, `@nxlv/python`, a secrets manager, a staging environment.
