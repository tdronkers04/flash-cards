# Monorepo Workspaces and Nx

## What a monorepo is

A **monorepo** keeps several projects (here: a React PWA, a FastAPI service, a generated API client) in **one Git repository**. One PR can change the API, regenerate the client and update the frontend together. CI checks all of them against the same commit.

A monorepo has two layers. Keep them separate in your head:

| Layer                 | Job                                                               | Tool here              |
| --------------------- | ----------------------------------------------------------------- | ---------------------- |
| **Workspace**         | Install dependencies and link local packages to each other        | pnpm (TS), uv (Python) |
| **Task orchestrator** | Run `lint`/`test`/`build` across projects, in order, with caching | Nx                     |

Nx doesn't install anything. pnpm and uv don't know about tasks. Every Nx target wraps a plain command that also works without Nx.

## The pnpm workspace

`pnpm-workspace.yaml` declares which folders hold packages:

```yaml
packages:
  - apps/*
  - libs/*
```

- **One lockfile** (`pnpm-lock.yaml`) for the whole repo, so every package resolves the same versions.
- **`workspace:*`** dependencies link local packages. `apps/web` will depend on `"@flashcards/api-client": "workspace:*"` and get a symlink, not a copy from npm.
- **Strict `node_modules`**: a package can import only what it declares. pnpm stores packages once in a global content-addressable store and hard-links them in, so installs are fast and disk-cheap.

### Catalogs

A **catalog** is a single list of versions in `pnpm-workspace.yaml`:

```yaml
catalog:
  typescript: ~6.0.3
```

Packages then write `"typescript": "catalog:"` instead of a version. One edit upgrades TypeScript everywhere, and two apps can't drift onto different versions.

### Supply-chain guards (pnpm 11+)

- **`allowBuilds`**: dependencies may not run install scripts (`postinstall`) unless allowed. Install scripts are a common malware vector, so we allow only `nx`.
- **`minimumReleaseAge`**: pnpm won't install a version published in the last day or so. Many malicious releases get caught and pulled within hours. When `typescript-eslint@8.77.0` came out on the day this was set up, we pinned `~8.76.0` instead of excluding it from the guard.

## The uv workspace

The root `pyproject.toml` is a **virtual workspace root**: it has `[tool.uv.workspace]` but no `[project]`, so it isn't a package itself.

```toml
[tool.uv.workspace]
members = ["apps/*"]
```

- **One `uv.lock` and one `.venv`** for every Python member, which is the same idea as pnpm's single lockfile.
- **`[dependency-groups] dev`** holds repo-wide tools (Ruff). `uv sync` installs them.
- **`uv lock --check`** fails if `uv.lock` is out of date with any `pyproject.toml`. It runs in the git hook now, and in CI once the workflow lands (ticket 2).

## Version pins

Each tool reads its own native pin file, so editors, CI and Docker all agree without extra tooling:

| Pin         | File                               | Read by                          |
| ----------- | ---------------------------------- | -------------------------------- |
| Node 26     | `.node-version`                    | fnm, `actions/setup-node`        |
| Python 3.14 | `.python-version`                  | uv, `astral-sh/setup-uv`         |
| pnpm        | `packageManager` in `package.json` | pnpm itself, `pnpm/action-setup` |
| uv          | `[tool.uv] required-version`       | uv refuses to run if too old     |

## Nx

Nx builds a **project graph** (which projects exist and what depends on what), then runs **targets** over it.

- **Inferred plugins**: `@nx/eslint/plugin` sees an `eslint.config.mjs` in a project and adds a `lint` target automatically. TypeScript projects need almost no Nx config.
- **Hand-written `project.json`**: Nx can't infer Python targets, so `apps/api/project.json` will list them explicitly (`uv run ruff check`, `uv run pytest`, and so on).
- **Caching**: a target's result is stored under a hash of its **inputs**. Same inputs, same hash, and Nx replays the output instantly. `namedInputs` in `nx.json` define reusable input sets. `sharedGlobals` includes `.node-version`, so bumping Node invalidates every cache.
- **`nx affected`**: compares your branch with `main` (`defaultBase`), finds the changed files, walks the graph to every project that depends on them, and runs targets only there. This is what keeps CI fast as the repo grows.
- **`neverConnectToCloud: true`**: no remote cache yet, and no Nx Cloud prompts.

```sh
pnpm nx show projects          # what Nx sees
pnpm nx graph                  # interactive dependency graph
pnpm nx affected -t lint test  # only what this branch touched
```

## Git hooks: prek

`prek` is a fast, Rust reimplementation of `pre-commit` that reads the same `.pre-commit-config.yaml`. Hooks run on **staged files only** and stay fast (format, lint, whitespace, merge markers, `uv lock --check`). Slow checks (type checks, tests) belong in CI, because a slow hook trains people to use `--no-verify`.

Local hooks call the repo's own tools (`pnpm exec prettier`, `uv run ruff`), so the hook versions come from the lockfiles and never drift from CI.

## Dependabot and `nx migrate`

Dependabot opens one **grouped** PR per ecosystem per week (npm, uv, Actions, Docker) instead of dozens. It **ignores `nx` and `@nx/*`**, because a Nx upgrade often needs code and config changes. `nx migrate latest` bumps the versions _and_ writes migration scripts that rewrite your config.

## Key takeaways

1. **Workspace ≠ orchestrator.** pnpm/uv install and link. Nx schedules and caches tasks.
2. **One lockfile per language** for the whole repo.
3. **Catalogs** centralise versions, so one edit upgrades every package.
4. **Nx caches by input hash.** Correct `inputs` are what make caching safe.
5. **Fast hooks locally, slow checks in CI.**

## Mini-quiz

1. You run `pnpm add zod` inside `apps/web`. Which lockfile changes, and why only one?
2. What's the difference between `"typescript": "catalog:"` and `"@flashcards/api-client": "workspace:*"`?
3. Why does the root `pyproject.toml` have no `[project]` table?
4. You change only `apps/api/src/main.py`. Which projects does `nx affected -t test` run, and how does Nx decide?
5. You bump `.node-version` from 26 to 27. Why should every cached Nx result now be a miss?
6. Why aren't tests in the pre-commit hook?
7. Why does Dependabot ignore `@nx/*`?

<details>
<summary>Answers</summary>

1. The root `pnpm-lock.yaml`. A pnpm workspace has a single lockfile shared by every package.
2. `catalog:` takes a **version from the catalog** and still installs from npm. `workspace:*` **links a local package** in the repo instead of downloading one.
3. It's a **virtual workspace root**: it only groups members and holds shared dev tools. It isn't itself an installable package.
4. `api`, plus every project that depends on `api` in the project graph. Nx maps changed files to their owning projects, then follows dependency edges.
5. `.node-version` is part of the `sharedGlobals` named input, which feeds every target's hash. A different hash means a cache miss.
6. Hooks run on every commit. Slow hooks get skipped with `--no-verify`, and then nothing runs. Tests and type checks belong in CI, where they run on every push.
7. Nx upgrades often need config and code changes. `nx migrate` applies those automatically, and a plain version bump doesn't.

</details>
