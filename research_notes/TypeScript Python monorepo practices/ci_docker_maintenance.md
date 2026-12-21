# CI/CD, Docker, and Long-Term Maintenance for TypeScript + Python Monorepos (as of Dec 2026)

Context: a small personal flash-card PWA (TS frontend + FastAPI backend), built for learning. Each section says what is worth adopting now and what can wait.

## CI: affected-only runs, base/head SHAs, caching, distribution, speed

### Takeaway
Both Nx (`nx affected` plus `nrwl/nx-set-shas`) and Turborepo (`turbo run --affected`, which detects GitHub Actions automatically) need full git history (`fetch-depth: 0`, plus a blob/tree filter to keep the checkout small). Pair them with remote caching and per-ecosystem caches: the pnpm store and the uv cache via `astral-sh/setup-uv`. Avoid workflow-level `paths:` filters on required checks, because they block merges. At small scale, affected runs plus local caches are enough. Nx Agents and remote caching are optimizations for later.

### Cited Findings
**Nx**
- Nx's GitHub integration guide says to use `nx affected` instead of `nx run-many` in CI, so projects that can't have been broken are skipped. Affected runs work without an Nx Cloud account. — [Nx GitHub integration](https://nx.dev/docs/features/ci-features/github-integration)
- `nrwl/nx-set-shas` sets the base/head SHAs for `nx affected` by finding the **last successful workflow run** through the GitHub API, so failed deploys don't cause changes to be skipped on retry. It exports `NX_BASE`/`NX_HEAD`. — [nrwl/nx-set-shas](https://github.com/nrwl/nx-set-shas)
  - Requires `actions/checkout` with `fetch-depth: 0`, and optionally `filter: tree:0`. Current examples use `nrwl/nx-set-shas@v5` with `actions/checkout@v6`.
  - Inputs: `main-branch-name` (default `main`), `workflow-id` (e.g. `ci.yml`), `error-on-no-successful-workflow` (default `false`, which falls back to `HEAD~1` with a warning), and `fallback-sha`.
  - Permissions: `contents: read` and `actions: read`, plus `pull-requests: read` for merge queues.
- The Nx CI overview starts agents with `npx nx-cloud start-nx-agents` before installing dependencies, then runs `npx nx affected -t lint test build`. Agents are declared in `.nx/ci-config.yaml`. — [Nx CI overview](https://nx.dev/using-nx/ci-overview); [Distribute task execution](https://nx.dev/docs/features/ci-features/distribute-task-execution)
- Nx Agents assign individual *tasks* (not jobs) to machines, based on historical run times and the task graph. GitHub Actions only schedules whole jobs. — [Distribute task execution](https://nx.dev/docs/features/ci-features/distribute-task-execution)
- Vendor benchmark: Nx reports a 74% drop in wall-clock time and a 30% lower cost per run with Nx Agents on GitHub Actions. This is a vendor claim. — [Nx blog](https://nx.dev/blog/nx-agents-faster-cheaper-github-actions)
- Versioned Nx docs (19.nx.dev, 20.nx.dev) use older command syntax, such as `nx-cloud start-ci-run` and manual DTE recipes. Prefer the current `nx.dev/docs` pages. Outdated material: [Nx 20 DTE recipe](https://20.nx.dev/ci/recipes/dte/github-dte)

**Turborepo**
- `turbo run build --affected` runs only tasks in changed packages. On GitHub Actions it reads `GITHUB_BASE_REF` (for PRs) and `GITHUB_EVENT_PATH` (for pushes). On force pushes it compares against the parent of the branch's first commit. — [Turborepo: Constructing CI](https://turborepo.dev/docs/crafting-your-repository/constructing-ci)
- On a shallow clone, `--affected` falls back to running **all** tasks. With `actions/checkout`, use `filter: blob:none` and `fetch-depth: 0`. — [Turborepo: Constructing CI](https://turborepo.dev/docs/crafting-your-repository/constructing-ci)
- `TURBO_SCM_BASE` and `TURBO_SCM_HEAD` override the comparison range. Explicit `--base`/`--head` flags take precedence. Automatic GitHub base detection arrived in Turbo 2.2. — [Turbo 2.2 blog](https://turborepo.dev/blog/turbo-2-2-0); [system env vars](https://v2-7-6.turborepo.dev/docs/reference/system-environment-variables)
- `turbo query affected --packages web --exit-code` gives a yes/no answer (exit 1 if affected, 0 if not, 2 on error). Its JSON output includes reasons such as `FileChanged` and `DependencyChanged`. By default it compares against the merge-base with the default branch. — [Turborepo: Constructing CI](https://turborepo.dev/docs/crafting-your-repository/constructing-ci)
- Remote cache in CI uses `TURBO_TOKEN` and `TURBO_TEAM`. Vercel CI connects automatically. The docs recommend pinning the standalone binary (`curl -fsSL https://turborepo.dev/install | TURBO_VERSION=2.11.5 sh`; standalone releases start at 2.11.5) and writing `turbo run <task>` in CI. — [Turborepo: Constructing CI](https://turborepo.dev/docs/crafting-your-repository/constructing-ci)
- Troubleshooting from the same page: builds that pass on a cache miss but fail on a cache hit point to a wrong `outputs` key. Cache hits across environments point to missing `env`/`globalEnv` keys. — [Turborepo: Constructing CI](https://turborepo.dev/docs/crafting-your-repository/constructing-ci)
- Note: the Turborepo docs moved from turborepo.com to **turborepo.dev** (301 redirect). Some search results say `turbo-ignore` is deprecated in favor of `turbo query affected`, but the CI page I fetched doesn't mention `turbo-ignore`. — [Turborepo docs](https://turborepo.dev/docs/guides/tools/docker)

**Python caching (uv)**
- `astral-sh/setup-uv` (latest shown is v10.4.2, examples pinned by SHA) has `enable-cache` (default `auto`: on for GitHub-hosted runners, off for self-hosted, and off for release, tag, `pull_request_target`, and `workflow_run` events). The default `cache-dependency-glob` covers `pyproject.toml`, `uv.lock`, and requirements files. `prune-cache` and `python-version` (which sets `UV_PYTHON`) are also available. — [astral-sh/setup-uv](https://github.com/astral-sh/setup-uv)
- Practitioner advice: enforce lockfiles in CI for both ecosystems, with `pnpm install --frozen-lockfile` and `uv sync --frozen`. — [DEV: Polyglot monorepo](https://dev.to/_mh/polyglot-monorepo-magic-typescript-python-and-go-in-one-repo-298n)
- Case study: a team that added Python to a pnpm monorepo found production dependencies downloaded twice in CI (once in the Docker build, once under uv), eventually filling the runner's disk. Their pnpm workaround couldn't be extended to Python tooling. — [Medium: Python and TypeScript in a monorepo](https://medium.com/@julien.barbay/python-and-typescript-in-a-monorepo-c862a3bacddb)

**GitHub path filters: a pitfall**
- If a workflow is skipped by `paths:` filtering, its checks stay "Pending". A PR that requires those checks is then blocked from merging. GitHub's docs say not to use path or branch filtering on workflows that are required to pass. — [GitHub: Troubleshooting required status checks](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)
- A *job* skipped by an `if:` condition reports "Success" and doesn't block merging. The standard workaround is to always run the workflow and decide inside it (job `if:`, or a path-check step). — [GitHub: Using conditions](https://docs.github.com/en/actions/using-jobs/using-conditions-to-control-job-execution)
- Merge queues need a `merge_group` trigger on required workflows. — [GitHub: Managing a merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)

### Inferences
- For this project with Nx: one `ci.yml` that runs on `pull_request` and `push` to main, with checkout (`fetch-depth: 0`, `filter: tree:0`), `nx-set-shas`, pnpm with `setup-node` `cache: pnpm`, and `setup-uv` with `enable-cache`, then `nx affected -t lint test build typecheck`. Both apps change in most PRs at this size, so "affected" mostly teaches the concept. It doesn't save much time yet.
- `nx-set-shas` matters most on pushes to main. It compares against the last *green* commit rather than `HEAD~1`, so a broken commit's projects get retested.
- Skip Nx Agents and DTE. They pay off only when the task graph is wide enough that a single runner is the bottleneck. The free Nx Cloud remote cache is worth trying as a learning exercise, but it's optional.
- Prefer native task-runner "affected" logic to `paths:` filters. The task runner knows about cross-project dependencies (for example, a shared OpenAPI-generated client); path globs don't.

### Gaps
- I did not verify the current Nx Cloud free/Hobby tier limits or pricing in 2026.
- I did not verify current Vercel Remote Cache pricing for non-Vercel CI.
- I did not fetch the `pnpm/action-setup` + `actions/setup-node` `cache: pnpm` docs. The pattern is widely known, but this research doesn't source it.
- I did not fetch `dorny/paths-filter` docs. It's the usual way to do path checks inside an always-running workflow.

## Docker: per-app images from a monorepo

### Takeaway
Build each app's image from the repo root as context. Copy dependency manifests first, then install (cached layer), then copy the source. On the JS side, `turbo prune <app> --docker` (or an Nx-generated pruned lockfile) produces a minimal manifest set. On the Python side, uv's documented pattern is a cache mount plus `uv sync --frozen --no-install-project` (or `--no-install-workspace`), then `uv sync --locked --no-editable`, then copying only `.venv` into a slim runtime stage. Docker Compose `develop.watch` covers local dev.

### Cited Findings
**uv / Python (official Astral guide)**
- Pin uv: `COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /bin/`, or pin a SHA256 digest for reproducibility. — [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/)
- Use intermediate layers: install dependencies before copying the project, so dependency layers stay cached when only code changes. — [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/)
  ```dockerfile
  RUN --mount=type=cache,target=/root/.cache/uv \
      --mount=type=bind,source=uv.lock,target=uv.lock \
      uv sync --frozen --no-install-project
  COPY . /app
  RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked
  ```
- Use `--frozen` for the first sync (`pyproject.toml` isn't copied yet, so uv can't validate the lockfile) and `--locked` for the final sync. — [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/)
- In workspaces, use `uv sync --frozen --no-install-workspace` for the initial dependency layer, which excludes the project and all workspace members. — [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/)
- Set `UV_LINK_MODE=copy` (it silences link warnings when the cache mount and target are on different filesystems), `UV_COMPILE_BYTECODE=1` (faster startup, at the cost of longer builds and larger images), and `UV_NO_DEV=1` (skips dev dependencies). — [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/)
- Multi-stage: in the builder, run `uv sync --locked --no-editable`, then copy only `/app/.venv` to the final image without the source, e.g. `CMD ["/app/.venv/bin/hello"]`. — [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/)
- Put `.venv` in `.dockerignore` (it's platform-specific). You can also avoid shipping uv by bind-mounting the binary for one step only. — [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/)
- uv workspaces share one lockfile and a single intersected `requires-python`. Services with incompatible Python needs may be better off as separate environments. — [explainx.ai monorepo guide (citing uv docs)](https://explainx.ai/blog/what-are-monorepos-101) (secondary source)
- uv errors when a `members` glob matches a directory without a `pyproject.toml`. — [DEV: Polyglot monorepo](https://dev.to/_mh/polyglot-monorepo-magic-typescript-python-and-go-in-one-repo-298n)

**Turborepo / JS**
- `turbo prune api --docker` writes `out/json/` (only `package.json` files), `out/full/` (full source of the needed workspaces plus root `package.json`/`turbo.json`), and a pruned lockfile. — [Turborepo Docker guide](https://turborepo.dev/docs/guides/tools/docker)
- Recommended stages: `base` → `prepare` (install pinned turbo and run `turbo prune web --docker`) → `builder` (copy `out/json`, install, copy `out/full`, build) → `runner` (non-root user, copy only build output, e.g. Next standalone). — [Turborepo Docker guide](https://turborepo.dev/docs/guides/tools/docker)
- Without pruning, a root lockfile change from adding a package to `apps/web` makes `apps/api` redeploy and rerun install. — [Turborepo Docker guide](https://turborepo.dev/docs/guides/tools/docker)
- Remote cache inside Docker: pass `TURBO_TEAM`/`TURBO_TOKEN` as build args, which the multi-stage build keeps out of the final image. Exclude `node_modules` in `.dockerignore`. — [Turborepo Docker guide](https://turborepo.dev/docs/guides/tools/docker)
  - Caveat (my inference): BuildKit `--mount=type=secret` is generally safer than build args for tokens, because build args can show up in image history in the builder stage.

**Nx**
- The `@nx/docker` plugin (Nx ≥ 21.4) infers `docker:build`, `docker:run`, and `nx-release-publish` targets for any project with a `Dockerfile`. — [Nx Docker intro](https://nx.dev/docs/technologies/build-tools/docker/introduction)
- Nx Release can version, changelog, and publish Docker images (`release.docker.repositoryName` per project; `nx release --dockerVersionScheme=production --first-release --dry-run`). The docs mark Docker release support as **experimental**, subject to breaking changes outside semver. — [Nx: Release Docker images](https://nx.dev/docs/guides/nx-release/release-docker-images)
- Third-party `@nx-tools/nx-docker` is deprecated (replaced by `@nx-tools/nx-container`). — [npm](https://npmjs.com/package/@nx-tools/nx-docker)

**docker-compose for local dev**
- `develop.watch` actions: `sync` (copy files into the running container, for hot reload), `rebuild` (rebuild the image, e.g. on `package.json`/lockfile changes), and `sync+restart` (for config changes). Run with `docker compose up --watch`. The service must use `build:` rather than only `image:`. `.dockerignore` applies, and paths don't support globs. — [Docker Compose file watch](https://docs.docker.com/compose/how-tos/file-watch/)

### Inferences
- For this project: `apps/api/Dockerfile`, multi-stage with uv as above, `python:3.x-slim` runtime, copying only `.venv` plus the app package. `apps/web` is a static PWA build, so an nginx/caddy image or static hosting is simpler than a Node runtime image.
- Build context is the repo root, with a strict root `.dockerignore` (`node_modules`, `.venv`, `.nx`, `dist`, `.git`). That keeps context small without per-app pruning tools at this scale.
- Compose locally: `api` (with `sync` on `apps/api/src` and `rebuild` on `uv.lock`), `db` (Postgres), and optionally `web`. Many people run the Vite dev server on the host for faster HMR and containerize only the API and DB.
- `@nx/docker` is useful for learning (`nx affected -t docker:build` builds only the images that changed), but it's experimental. A plain `docker build` target in `project.json` is the stable alternative.

### Gaps
- The uv Docker guide page doesn't cover `uv sync --package <member>`, and I did not fetch uv's workspace docs to confirm how it behaves when building a single workspace member's image.
- I found no first-party source for Nx's own pruned-lockfile generation for Docker (e.g. `generatePackageJson` / `generateLockfile` options) in 2026 docs.
- I found no benchmark on how much build-context size matters for small repos.

## Dependency maintenance: Renovate vs Dependabot, catalogs, uv, single-version policy

### Takeaway
Both bots now handle both ecosystems. Dependabot added pnpm catalogs (GA Feb 2025), uv version updates (GA Mar 2025), and uv security updates (Dec 2025). Renovate's pep621 manager supports `uv.lock` and uv workspaces, and it offers more flexible grouping and automerge, plus monorepo presets. For a single-version policy, use pnpm catalogs on the TS side and a single uv workspace lockfile on the Python side. Dependabot is the zero-setup choice for a small repo. Renovate is the choice when you want grouping and automerge control.

### Cited Findings
- Dependabot fully supports pnpm workspace catalogs (GA 2025-02-04), with scoped updates per workspace. — [GitHub changelog](https://github.blog/changelog/2025-02-04-dependabot-now-supports-pnpm-workspace-catalogs-ga/)
- Dependabot version updates support uv (GA 2025-03-13). You enable it with a `uv` package-ecosystem entry. — [GitHub changelog](https://github.blog/changelog/2025-03-13-dependabot-version-updates-now-support-uv-in-general-availability/); [uv Dependabot guide](https://docs.astral.sh/uv/guides/integration/dependabot/)
- Dependabot security updates support uv (2025-12-16). — [GitHub changelog](https://github.blog/changelog/2025-12-16-dependabot-security-updates-now-support-uv/)
- Dependabot uv caveats:
  - The uv docs say "some use cases are not yet working" and point to astral-sh/uv#2512. — [uv Dependabot guide](https://docs.astral.sh/uv/guides/integration/dependabot/)
  - The uv ecosystem always uses the `increase` strategy, which rewrites lower bounds in `pyproject.toml` to the latest version. Run `uv lock --check` in CI. — [Classmethod](https://dev.classmethod.jp/en/articles/dependabot-uv-versioning-pitfall/)
  - `versioning-strategy: lockfile-only` reported broken for uv. — [MongoDB Jira PYTHON-5980](https://jira.mongodb.org/browse/PYTHON-5980)
  - If you use uv `exclude-newer`, configure a matching cooldown in Dependabot. — [pydevtools](https://pydevtools.com/handbook/how-to/how-to-keep-uv-dependencies-updated-with-dependabot/)
- Renovate's PEP 621 manager supports uv, including `uv.lock` and uv workspaces. It extracts `tool.uv.dev-dependencies` and `tool.uv.sources`. `uv.lock` supports `lockFileMaintenance` (delegated to the uv CLI). Transitive dependencies in `uv.lock` are updated only to remediate vulnerabilities. Only the `pypi` datasource is supported. — [Renovate pep621 manager](https://docs.renovatebot.com/modules/manager/pep621/)
- uv publishes a Renovate guide too. — [uv Renovate guide](https://docs.astral.sh/uv/guides/integration/renovate/index.md)
- Renovate groups updates via `packageRules[].groupName` and ships "monorepo presets" that group packages released together (e.g. all `@nx/*`). Renovate still splits major from non-major, so a grouped set crossing a major boundary yields two PRs. — [Renovate monorepo presets](https://docs.renovatebot.com/presets-monorepo); [GitLab MR example](https://gitlab.com/gitlab-com/public-sector/pipeline/-/merge_requests/110)
- pnpm catalogs define shared version specifiers in `pnpm-workspace.yaml` (a default `catalog` or named `catalogs`), referenced as `catalog:` in package.json. This is the TS-side single-version policy. — [pnpm catalogs](https://pnpm.io/catalogs); [Kartones blog](https://blog.kartones.net/post/using-pnpm-catalogs-in-monorepos/)
- Practitioner advice: use catalogs to "kill drift" between packages. — [tomodahinata blog](https://tomodahinata.com/en/blog/pnpm-turborepo-monorepo-architecture-type-coverage-guide)

### Inferences
- For this project, Dependabot with two ecosystems (`npm` at the root for pnpm, `uv` at the root), weekly schedule, and `groups` to batch minor/patch updates is enough. Renovate is worth it later for automerge of green patch updates and group presets such as `@nx/*` (Nx packages must move together, and `nx migrate` is the supported path for Nx upgrades).
- Single-version policy on the Python side comes for free with a single uv workspace and one `uv.lock` at the root. On the TS side, it comes from catalogs plus one lockfile.
- Add `uv lock --check` and `pnpm install --frozen-lockfile` to CI so bot PRs and humans can't drift manifests from lockfiles.

### Gaps
- I did not verify whether Renovate's npm manager natively updates `catalog:` entries in 2026. The GitLab MR used a custom regex manager, which suggests native support may be partial or recent.
- I found no head-to-head 2026 comparison of Renovate and Dependabot specific to polyglot repos.

## Versioning & release

### Takeaway
Versioning matters for **published libraries**. Deployable **apps** usually need only commit SHA or date image tags plus a changelog, if anything. Changesets is JS-only: v3 shipped Aug 2026, ESM-only, Node ≥ 22.11, pnpm 10. Nx Release is built in, supports version plans (changesets-style) or conventional commits, release groups (fixed or independent), and experimental Docker image releases. release-please is a bot-driven, conventional-commit release-PR workflow.

### Cited Findings
- Changesets v3 released **2026-08-11**, its first major release in about seven years. Changes:
  - ESM-only. Minimum Node 22.11, pnpm 10, npm 10.9, Yarn 4.5.2 (no Yarn Classic).
  - Peer-dependency bumps now give dependents a patch bump, not a major one.
  - Private packages are no longer versioned unless opted in.
  - Renames: `changeset tag` → `changeset git-tag`, `--sinceMaster` → `--since=main`, and the `prettier` option → `format`.
  - `changeset version` now exits 1 when there's nothing to release, which can break CI scripts.
  - New `pack` and `publish-plan` commands, and sub-actions for npm trusted publishing.
  - It is described as a tool for *JavaScript* monorepos. Any pre-v3 Changesets guidance is now partially outdated.

  — [InfoQ, Sep 2026](https://infoq.com/news/2026/09/changesets-v3-release)
- Nx Release supports version plans (file-based, like changesets), conventional-commit-based versioning, and release groups for fixed or independent schedules. — [Nx release docs](https://nx.dev/docs/guides/nx-release); [Nx blog: versioning in a monorepo](https://nx.dev/blog/versioning-and-releasing-packages-in-a-monorepo)
- Nx Release can version, changelog, and publish Docker images, but this is experimental. — [Nx: Release Docker images](https://nx.dev/docs/guides/nx-release/release-docker-images)
- release-please (Google) is conventional-commit-based, supports monorepos, and uses a PR-based workflow. Comparison sites call it strongest for GitHub PR-driven releases. — [itechguides comparison](https://www.itechguides.com/compare/changesets-vs-release-please/) (aggregator, lower confidence)
- Practitioner view: Nx Release is "powerful and well-integrated if you're already in Nx; heavier if your repo isn't". Changesets is chosen for "intentional", human-written release intent over semantic-release automation. — [bonvoy comparison](https://zweer.github.io/bonvoy/comparison.html); [Intentional releases blog](https://xnok.github.io/infra-bootstrap-tools/blog/intentional-releases-changesets/)

### Inferences
- For this project, two deployable apps and no published packages means no version bumping at all. Tag Docker images with the git SHA (and `latest`/`main`), and let conventional commits serve as the change history. If you want to learn release tooling, `nx release` with a single fixed group or release-please on the API is the least overhead. Changesets adds little since nothing gets published to npm, and it doesn't cover the Python package.
- Fixed versioning (everything shares one version) suits a tightly coupled frontend plus API pair. Independent versioning matters when separately consumed libraries exist.

### Gaps
- I did not verify release-please's current Python (`release-type: python`) support and monorepo manifest config from primary docs in this pass.
- I did not verify whether Nx Release can bump `pyproject.toml` versions natively or only via plugins (e.g. `@nxlv/python`).

## Governance: CODEOWNERS, boundaries, commits, hooks, ADRs

### Takeaway
Nx enforces architecture with project **tags** plus `depConstraints`. The ESLint rule `@nx/enforce-module-boundaries` covers TS imports. The `@nx/conformance` `enforce-project-boundaries` rule checks the language-agnostic project graph, which covers Python too, but its licensing tier is unverified. Add conventional commits (needed by release-please and Nx Release's commit-based mode), pre-commit hooks that run fast checks, CODEOWNERS (mostly relevant with multiple contributors), and ADRs for decisions.

### Cited Findings
- Tags (e.g. `scope:client`, `scope:shared`, `type:feature`) live in `project.json`/`package.json`. Constraints use `sourceTag` plus `onlyDependOnLibsWithTags`, with exact, regex, or basic glob matching. Untagged projects can't depend on anything unless `*` is allowed. — [Nx: Enforce module boundaries](https://nx.dev/docs/features/enforce-module-boundaries)
- ESLint rule (TS imports and package.json dependencies, run during lint; Oxlint support is experimental) vs Conformance rule `@nx/conformance/enforce-project-boundaries` (any language, checks the Nx graph, run via `nx conformance:check` in CI, configured in `nx.json` with `onlyDependOnProjectsWithTags`). — [Nx: Enforce module boundaries](https://nx.dev/docs/features/enforce-module-boundaries)
- Tags can be combined on multiple dimensions (scope plus type). — [Nx: Tag multiple dimensions](https://nx.dev/docs/guides/enforce-module-boundaries/tag-multiple-dimensions)
- Practitioner guidance (TS side): export raw TS from internal shared packages, version shared tsconfigs, define explicit task `inputs`, pin turbo/nx versions in package.json and CI, and gate type coverage in CI. — [Outstand](https://www.outstand.so/blog/typescript-monorepo-setup); [Sprinx](https://www.sprinx.pl/en/blog/typescript-monorepos-turborepo); [tomodahinata](https://tomodahinata.com/en/blog/pnpm-turborepo-monorepo-architecture-type-coverage-guide)
- pnpm requires each consuming package to list its workspace dependencies in its own package.json. Implicit hoisting is not a contract. — [Nx blog: Managing TS packages in monorepos (Jan 2025)](https://nx.dev/blog/managing-ts-packages-in-monorepos)

### Inferences
- For this project:
  - Tag `apps/web` as `scope:web,type:app`, `apps/api` as `scope:api,type:app`, and any shared contract (e.g. OpenAPI-generated TS client) as `type:shared`.
  - The most valuable boundary is "web may depend only on the generated API client, never on API internals". The TS ESLint rule covers that.
  - CODEOWNERS adds little for a single developer. It's still a cheap learning exercise and documents ownership if collaborators join.
- Pre-commit: one hook runner for both ecosystems, such as `lefthook` or `pre-commit`, running Biome/ESLint and Prettier for TS and `ruff check`/`ruff format` for Python on staged files, plus commitlint. Keep heavy checks (tests, typecheck) in CI so hooks stay under a few seconds.
- Avoiding a "big ball of mud" comes down to the API contract between TS and Python. Generate types from FastAPI's OpenAPI schema into a lib so drift fails the build, and record decisions as ADRs in `docs/adr/` (the project already uses this layout).

### Gaps
- I could not confirm whether `@nx/conformance` requires a paid Nx Enterprise/Powerpack license. The docs page doesn't say.
- I found no primary sources on `@nxlv/python` tagging or boundary behavior.
- I did not research CODEOWNERS behavior in monorepos (e.g. required reviews per path) from GitHub docs in this pass.

## Common anti-patterns and lessons learned

### Takeaway
Recurring failures in TS+Python monorepos:
- Running everything on every PR.
- Shallow clones that silently disable "affected" logic.
- Path-filtered required checks that block merges.
- Duplicated dependency installs, Docker vs CI, that blow up disk and time.
- Wrong cache `outputs`/`env` keys causing false cache hits.
- Lockfile drift from bots rewriting bounds.
- Treating hoisted dependencies or implicit imports as contracts.
- Over-adopting enterprise tooling (DTE, independent versioning) at small scale.

### Cited Findings
- Shallow clone → `--affected` runs everything (Turbo). `nx-set-shas` also needs `fetch-depth: 0`. — [Turborepo CI](https://turborepo.dev/docs/crafting-your-repository/constructing-ci); [nx-set-shas](https://github.com/nrwl/nx-set-shas)
- Path-filtered required workflows stay pending and block merges. — [GitHub docs](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)
- Comparing against `HEAD~1` instead of the last successful run can skip retesting after failures, which is why `nx-set-shas` exists. — [nx-set-shas](https://github.com/nrwl/nx-set-shas)
- Duplicate dependency downloads in CI (Docker build plus uv) filled runner disks after Python was added to a pnpm repo. — [Medium](https://medium.com/@julien.barbay/python-and-typescript-in-a-monorepo-c862a3bacddb)
- Cache misconfiguration: missing `outputs` causes builds that fail only on a cache hit. Missing `env` causes cross-environment cache hits. — [Turborepo CI](https://turborepo.dev/docs/crafting-your-repository/constructing-ci)
- Without pruning, any root lockfile change redeploys every image. — [Turborepo Docker](https://turborepo.dev/docs/guides/tools/docker)
- Dependabot's uv `increase` strategy rewrites lower bounds, so add `uv lock --check`. — [Classmethod](https://dev.classmethod.jp/en/articles/dependabot-uv-versioning-pitfall/)
- A uv workspace forces one shared `requires-python`, and members globs must only match real packages. — [explainx.ai](https://explainx.ai/blog/what-are-monorepos-101); [DEV](https://dev.to/_mh/polyglot-monorepo-magic-typescript-python-and-go-in-one-repo-298n)
- Changesets v3 now exits 1 on "nothing to release", which breaks unconditional CI scripts. — [InfoQ](https://infoq.com/news/2026/09/changesets-v3-release)

### Inferences
- **Adopt now** (small scale, high learning value):
  - Nx with `nx affected` and `nx-set-shas`.
  - setup-uv and pnpm caching.
  - Frozen lockfiles and `uv lock --check`.
  - A multi-stage uv Dockerfile for the API.
  - Compose with `develop.watch`.
  - Dependabot (grouped).
  - pnpm catalogs.
  - Conventional commits, ruff/biome pre-commit, Nx tags with the ESLint boundary rule, ADRs.
- **Later / only if needed:**
  - Nx Agents/DTE.
  - Paid remote cache.
  - Renovate automerge.
  - `@nx/docker` release publishing (experimental).
  - Changesets or independent versioning (no published packages).
  - CODEOWNERS enforcement.
  - Conformance (licensing unclear).

### Gaps
- I found few rigorous 2025-2026 case studies specifically on TS+Python monorepos. Most material is single-author blog posts, which is lower confidence.
