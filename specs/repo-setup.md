## Problem Statement

The repository is empty apart from agent documentation. I want to build a full-stack flash card progressive web app with a TypeScript/React front end and a Python/FastAPI back end, and deploy it on Railway. Without an agreed repository organization, toolchain and deployment topology, each feature would reinvent those choices, deploys would be fragile, and the app could not be shipped reliably. I need a deployable foundation first: a repo where both halves build, are checked in CI, and run on Railway behind a single origin, before any product feature is built.

## Solution

A monorepo containing two independent projects, a backend and a frontend, each built from its own Dockerfile and deployed to Railway as its own service. The browser talks to exactly one origin: the frontend service serves the single-page app and proxies `/api/*` to the backend over Railway's private network, so the backend has no public domain and no CORS configuration is needed. The Railway project (services, Postgres, variables, health check, migration step) is defined as code in the repo. A single always-running CI workflow checks each side, and Railway's GitHub integration deploys `main` only after CI passes. The first deliverable is a thin vertical slice that proves all of this end to end: a health endpoint backed by the database, a minimal installable PWA shell, and a CI smoke test that exercises the deployed HTTP surface.

## User Stories

1. As a developer, I want the backend and frontend to live in separate top-level projects, so that each has its own lockfile, toolchain and build and neither needs the other to install or test.
2. As a developer, I want one root command runner, so that I can start, test, lint and regenerate the API client across both projects with short consistent commands.
3. As a developer, I want a root command that lists all available tasks, so that I can discover how to work in the repo without reading docs.
4. As a developer, I want local Postgres provided by a single compose file, so that I can run the database without installing it on my machine.
5. As a developer, I want the backend and frontend to run natively against that local database, so that I get fast hot reload and normal debugging.
6. As a developer, I want the frontend dev server to proxy `/api` to the local backend, so that local development is same-origin exactly like production.
7. As a developer, I want the Python and Node versions pinned in files that both local tooling and the Dockerfiles read, so that local, CI and production run identical versions.
8. As a developer, I want lockfiles committed and installs to fail if they are out of date, so that builds are reproducible.
9. As a developer, I want the frontend package manager activated through corepack with a pinned version, so that everyone uses the same pnpm without a global install step.
10. As a developer, I want Python linting and formatting handled by one fast tool, so that style is not debated in review.
11. As a developer, I want Python type checking in CI and in the lint command, so that type errors in FastAPI, Pydantic and SQLAlchemy code are caught before merge.
12. As a developer, I want TypeScript linting and formatting handled by one tool, so that frontend style is consistent with minimal config.
13. As a developer, I want TypeScript in strict mode, so that type errors are caught at build time.
14. As a developer, I want a `.env.example` in each project listing every variable it reads, so that I know what to configure locally.
15. As a developer, I want real `.env` files ignored by git, so that local values and secrets never get committed.
16. As a developer, I want the backend to fail fast at startup when a required setting is missing, so that misconfiguration is obvious instead of surfacing as a runtime error later.
17. As a developer, I want the backend database URL accepted in the form Railway provides, so that I never hand-edit the connection string in Railway.
18. As a developer, I want database schema changes captured as versioned migrations, so that every environment reaches the same schema.
19. As a developer, I want migrations to run automatically before a new backend version takes traffic, so that deploys do not require manual database steps.
20. As a developer, I want a way to generate a draft migration from model changes, so that routine schema work is fast.
21. As a developer, I want the backend to expose an OpenAPI schema, so that a typed client can be generated from it.
22. As a developer, I want a single command that regenerates the TypeScript API client from the backend schema, so that the frontend types always match the backend.
23. As a developer, I want the generated API client committed to the repo, so that the frontend build never needs backend code and Railway can build each service from its own folder.
24. As a developer, I want CI to fail when the committed API client is stale, so that a backend API change cannot merge without the client being updated.
25. As a developer, I want the backend to expose a health endpoint that checks database connectivity, so that Railway and CI can tell whether the service is actually working.
26. As a developer, I want unrelated changes not to redeploy a service, so that deploys are fast and noise is low.
27. As a developer, I want the frontend to be an installable PWA shell from day one, so that service worker and caching behavior are proven before features depend on them.
28. As a developer, I want a service worker update strategy that works reliably across deploys, so that users never get stuck on a stale app version.
29. As a maintainer, I want a single CI workflow that always runs on every pull request and push, so that there is always a result for the required check and for Railway to wait on.
30. As a maintainer, I want CI jobs for the backend, the frontend and the API client to be skipped when their area is unchanged, so that CI stays fast without leaving the workflow unreported.
31. As a maintainer, I want CI to run linting, type checking and tests for each side, so that regressions are caught before merge.
32. As a maintainer, I want CI to build both Docker images and smoke test them together with Postgres, so that deployment problems are found before Railway sees the commit.
33. As a maintainer, I want `main` protected so that changes land only through pull requests, so that history stays reviewable and small.
34. As a maintainer, I want the CI workflow added as a required check on `main` once it has run for the first time, so that failing code cannot be merged.
35. As a maintainer, I want to be able to merge my own pull requests without a second approver, so that solo development is not blocked.
36. As a maintainer, I want weekly grouped dependency update pull requests for Python, JavaScript, Docker base images and GitHub Actions, so that dependencies and base images do not go stale.
37. As a maintainer, I want only three ADRs written for the hard-to-reverse deployment decisions, so that the reasoning is recorded without documenting every tool choice.
38. As a maintainer, I want smaller tooling choices recorded briefly in the README or agent instructions, so that conventions are discoverable.
39. As a maintainer, I want no local git hooks for now, so that commits stay fast and CI remains the single enforcement point.
40. As a maintainer, I want pull requests to stay small and focused, so that each piece of the setup is reviewable on its own.
41. As a Railway operator, I want the whole Railway project defined in code in the repo, so that the deploy setup is reviewable in pull requests and reproducible.
42. As a Railway operator, I want the infrastructure-as-code approach to avoid the deprecated JSON and TOML config files, so that the setup keeps working after Railway stopped reading them.
43. As a Railway operator, I want the backend and frontend to be separate services with their own root directories and watch patterns, so that each deploys only when its own code changes.
44. As a Railway operator, I want a managed Postgres service in the project, so that the backend has a database with automatic private networking.
45. As a Railway operator, I want the backend to reach Postgres by a reference variable, so that no connection string is copied by hand.
46. As a Railway operator, I want the backend to have no public domain, so that the only internet-facing surface is the frontend.
47. As a Railway operator, I want the frontend to reach the backend over the private network, so that API traffic never leaves Railway.
48. As a Railway operator, I want Railway to wait for CI before deploying, so that a commit that fails CI never reaches production.
49. As a Railway operator, I want a failed health check to stop a new backend version from replacing a working one, so that a bad deploy does not cause downtime.
50. As a Railway operator, I want real secrets set directly in Railway and only their existence referenced in the repo, so that secrets never enter git.
51. As a Railway operator, I want the project to start with only a production environment, so that there is nothing extra to maintain until it is needed.
52. As a Railway operator, I want staging to be addable later from the same code definition, so that growing the setup is a small change.
53. As an end user, I want the app to load from a single address, so that it behaves like one product.
54. As an end user, I want deep links into the app to load correctly when opened directly or refreshed, so that bookmarks and shared URLs work.
55. As an end user, I want to be able to install the app to my device, so that it launches like a native app.
56. As an end user, I want the app shell to keep working with a poor or missing connection, so that the foundation supports the offline-first features that will follow.
57. As an end user, I want sessions to work in all major browsers including Safari, so that sign-in will not be broken by third-party cookie rules in later features.
58. As an end user, I want a new version of the app to be picked up promptly after a deploy, so that I do not run outdated code for long.
59. As a future contributor, I want to clone the repo and be running locally from the README and one or two commands, so that onboarding is quick.
60. As a future feature author, I want an established place and convention for new backend routes, migrations and frontend features, so that new work follows the same structure.

## Implementation Decisions

**Repository shape**
- A monorepo with two self-contained projects, `backend` and `frontend`. There is no root-level JavaScript workspace and no root package manifest. Shared items sit at the root as plain files: the task runner file, the local compose file, the Railway code definition, CI and dependency-update config, and docs.
- The Railway code definition has its own minimal package manifest, contained in its own folder, to install the Railway SDK. It does not make the repo a workspace.

**Backend**
- Python 3.13, managed with uv, packaged as an installable `src`-layout project. The project must declare a build system so the package installs in production.
- FastAPI app created through an app factory. Routes are organized as routers.
- SQLAlchemy 2 with the psycopg 3 driver, one driver used for both the application and Alembic. Alembic manages migrations.
- Settings are read from environment variables through a typed settings object and validated at startup. The settings layer converts the `postgresql://` URL that Railway provides into the scheme the driver requires.
- A health endpoint verifies a database round trip and returns success only when the database is reachable.
- Quality tooling: ruff for lint and format, pyright for type checking, pytest for tests.
- The backend listens on all interfaces on the port supplied by the platform.

**Frontend**
- Vite single-page app with React and strict TypeScript, no server-side rendering and no Next.js.
- pnpm, activated through corepack with the version pinned in the package manifest. Node 26, pinned in a version file.
- PWA support through the Vite PWA plugin (Workbox) with an installable manifest and a service worker that updates predictably.
- TanStack Query is the data-fetching layer. Biome handles lint and format. Vitest and Testing Library for unit and component tests. Playwright is the end-to-end test tool, installed and ready but not required to carry tests in this spec.
- The API client is generated from the backend's OpenAPI schema and committed. It is generated code and is not hand-edited.
- The dev server proxies `/api` to the local backend, mirroring production.
- Source is organized by feature, with shared UI separate from feature code.

**Deployment topology on Railway**
- Two services, backend and frontend, plus a Railway Postgres database, in one project with a single `production` environment.
- Each service is built from its own Dockerfile and has its own root directory and watch patterns.
- The frontend image builds the SPA and serves it with Caddy. The same Caddy configuration handles the SPA fallback to `index.html`, no-cache headers for the service worker and `index.html`, immutable long-lived caching for hashed assets, and the `/api/*` reverse proxy to the backend's private address.
- The backend image uses the official uv image and installs with the lockfile enforced.
- The backend has no public domain. The frontend has the only public domain.
- The backend declares a health check path and runs migrations as its pre-deploy command.
- The backend receives the database URL by reference to the Postgres service. Real secrets are set in Railway and are not stored in the code definition.
- The Railway project is defined as code in the TypeScript infrastructure-as-code format at the repo root. The deprecated JSON and TOML service config files are not used. The code definition is applied by the user, and no Railway resources are created without the user's explicit confirmation.
- Deploys are triggered by Railway's GitHub integration on pushes to `main`, with wait-for-CI enabled.

**CI and GitHub**
- A single workflow that always runs on pull requests and pushes. A path-filter step inside it gates per-area jobs: backend (lint, types, tests), frontend (lint, types, tests, build), and API client staleness. An image build and smoke test job runs the deployed-surface checks.
- Dependabot is configured for weekly grouped updates across uv, pnpm, Docker and GitHub Actions.
- `main` is protected with required pull requests, no force pushes, no deletions, zero required approvals and admin bypass allowed. This is already applied. The required status check for the CI workflow is added after the workflow's first successful run on `main`, not before, since the check name does not exist until it has run.
- No local git hooks.

**Local development**
- The compose file runs only Postgres. Backend and frontend run natively. The task runner provides commands to start the database, run both apps, run all tests, lint everything, and regenerate the API client.

**Documentation**
- Exactly three ADRs: (1) monorepo of isolated Railway services built from their own Dockerfiles and defined as code, (2) the same-origin proxy with a private backend, (3) the committed generated API client with a CI staleness check.
- Tooling choices (Biome, pyright, task runner, no hooks, Dependabot) are recorded briefly in the README or agent instructions, not as ADRs.
- A README with local setup instructions, and agent instructions describing the conventions.

## Testing Decisions

- **What makes a good test here:** it exercises external behavior only, as a client of the deployed system would see it, and does not depend on internal module structure, file layout or framework details.
- **The single seam:** the deployed HTTP surface as the browser sees it. A CI job builds both Docker images, starts them with Postgres through the compose setup, and makes real HTTP requests to the frontend container.
- **Behaviors asserted at that seam:**
  - The API health request through the proxy succeeds, proving the backend image, the proxy, database connectivity and applied migrations.
  - The root path and a deep link both return the SPA's HTML entry document.
  - The service worker file and the HTML entry document are served with no-cache headers.
  - Hashed asset files are served with immutable long-lived cache headers.
  - The web app manifest is served and is valid for installation.
- **Other checks are tool gates, not behavior tests:** linting, formatting, type checking, a successful production build of each project, and the API client staleness comparison. They run in CI but are not part of the tested behavior of this spec.
- **Modules tested:** the whole deployed assembly (frontend image, backend image, database), not individual modules. The scaffolds contain almost no logic, so unit-level seams would only test the frameworks.
- **Prior art:** none, the repo has no existing tests. This spec establishes the first test and CI conventions. Later feature specs may add an in-process backend HTTP seam and frontend component tests.

## Out of Scope

- Authentication and user accounts. The decided direction (first-party credentials with cookie sessions, enabled by the same-origin proxy) is deferred to its own spec.
- Offline-first data storage, the sync protocol and conflict handling. An ADR will be needed before that work starts.
- The domain model: decks, cards, review scheduling and any glossary of flash card terms.
- Media or file uploads and object storage.
- A staging environment, custom domains, multiple regions or replicas.
- Local git hooks.
- Observability beyond the health check, such as tracing or dashboards.
- Applying the Railway code definition or deploying to Railway. These are done by the user, and Railway resources are not created without explicit confirmation.

## Further Notes

- **Suggested delivery order**, as small focused pull requests: (1) backend scaffold with health endpoint, Dockerfile and tests; (2) frontend scaffold with Dockerfile, Caddy configuration and PWA shell; (3) task runner, compose file, CI workflow with the deployed-surface smoke test, and the generated API client with its staleness check; (4) the Railway code definition and first deploy; (5) the three ADRs, README and agent instructions.
- After the CI workflow's first successful run on `main`, add it as a required status check on branch protection, with the user's confirmation.
- The repository is public, so nothing committed may contain secrets. This is why secrets live only in Railway.
- Railway stopped reading the legacy JSON and TOML service config files on 2026-12-01, which is why the code definition is the only supported route.
- Migrations run while the previous backend version still serves traffic, so they must be backward-compatible with it. Destructive schema changes should be split across two deploys.
