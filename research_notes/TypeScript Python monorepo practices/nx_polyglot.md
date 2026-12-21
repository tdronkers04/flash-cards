# Nx for a Polyglot TypeScript + Python Monorepo (as of Dec 2026)

Context: small personal project (flash-card PWA in TS + FastAPI backend). Research date 2026-12-20. Version data from the npm registry was queried directly on that date.

## 1. Current state of Nx (versions and key features)

### Takeaway
Nx is on major version 24 (24.0.0 shipped 2026-10-21; latest stable 24.1.1). The last three majors moved toward inferred tasks (removing executors), task-level affected, read-tracking caching, and agent/AI workflows (MCP server, agentic migrations). Self-hosted remote caching has been free since March 2025.

### Cited Findings
- **Release cadence (npm registry):** nx 22.0.0 came out 2025-10-22, 23.0.0 on 2026-06-16 and 24.0.0 on 2026-10-21. The `latest` tag is 24.1.1 and `next` is 24.2.0-beta.6. — [npm registry: nx](https://registry.npmjs.org/nx)
- **Nx 22 (Oct 23, 2025):**
  - Framed as "expanding the build platform" for CI and AI-assisted development.
  - Removed the CreateNodes v1 types and the deprecated versioning in nx release.
  - Later 22.x releases added Storybook 10 and Next 16 support (22.1), Angular 21 and tsgo (22.3), and task sandboxing plus worktree-aware caching (22.7).
  - [Nx 22 release](https://nx.dev/blog/nx-22-release); [Nx changelog](https://22.nx.dev/changelog); [Nx 22.7](https://nx.dev/blog/nx-22-7-release)
- **Nx 23 (June 17, 2026):**
  - Node 20 dropped; the minimum is now Node 22.
  - Daemon memory fell from about 1.5GB to about 200MB on the Nx repo. Restoring 1,110 cached tasks fell from about 17s to 1.16s.
  - Caching is worktree-aware.
  - Task sandboxing flags undeclared reads and writes. It is an Nx Cloud feature.
  - Agentic migrations (`nx migrate --run-migrations`, with `--agentic`) and agentic `nx import`.
  - `--multi-major-mode` (`direct` or `gradual`) for upgrades that cross more than one major.
  - `@nx/dotnet` reached GA.
  - `createNodesV2` was renamed to `createNodes`, and many executors are being moved to inferred plugins via `nx g convert-to-inferred`.
  - nx release breaking changes: the flat `releaseTagPattern` was removed, `adjustSemverBumpsForZeroMajorVersion` now defaults to true, and `releaseTag.strictPreid` now defaults to true.
  - [Nx 23 release](https://nx.dev/blog/nx-23-release)
- **Nx 24 (Oct 29, 2026):**
  - **Task-based affected is the default.** `nx affected` compares each task's inputs rather than whole projects, so a spec-only change reruns `test` but not `build`. Existing workspaces get `affected.legacy: true` until they remove it, and `--explain` shows why a task was or wasn't selected.
  - **Ultracache** records the files each task actually reads and hashes from those, "so incorrect `inputs` no longer cause false cache hits."
  - **`waitFor: "ready"`** with `readyWhen` (URL, port, log match and so on) lets a task wait for continuous tasks such as dev servers.
  - `@nx/oxlint` plugin, and Oxfmt support in `nx format`.
  - `nx configure-ai-agents` sets up agent sandbox allowances, and a `summary` output style shrinks test logs for agents.
  - Breaking changes:
    - 35 deprecated executors across 14 plugins were removed in favor of inferred tasks.
    - `composePlugins`, `withNx` and `nxViteTsPaths` were removed.
    - `dependsOn` now reads `self` and `dependencies` as project names; run `nx repair` to fix them.
    - `cache` in `targetDefaults` must now be keyed by executor, not target name.
    - `@nx/remix` is deprecated.
    - Nx Agents were renamed "workers".
  - The post lists Python under community plugins (`@nxlv/python`).
  - [Nx 24 release](https://nx.dev/blog/nx-24-release)
- **Inferred tasks ("Project Crystal"):** plugins read tool config files (for example `pyproject.toml`) through a `createNodes` API and produce targets automatically.
  - Inferred config has the lowest priority: `project.json` or `targetDefaults` in `nx.json` override it.
  - `nx show project <name>` shows what was inferred.
  - [Nx: add language support guide](https://nx.dev/docs/kb/add-language-support.md); [Nx multi-language support](https://nx.dev/docs/features/multi-language-support)
- **Remote cache:** in March 2025 Nx made self-hosted remote caching (the S3, GCS and Azure packages) free for everyone. It had been a paid Powerpack feature.
  - The packages need an activation key, which is generated automatically during install.
  - Conformance and Owners moved into the Enterprise plan.
  - Custom caches that rely on filesystem metadata stopped working in Nx 21, and the custom task runner API is deprecated in favor of the official packages or an OpenAPI-spec server.
  - [Nx Powerpack page](https://nx.dev/nx-enterprise/powerpack); [Self-hosted caching blog](https://nx.dev/blog/custom-runners-and-self-hosted-caching)
- **Nx MCP / AI:**
  - `npx nx configure-ai-agents` configures MCP and skills and writes `CLAUDE.md` and `AGENTS.md`.
  - The MCP server runs via `npx nx mcp` on Nx 21.4+ (older versions use `npx nx-mcp@latest`). It connects to Nx Cloud pipelines, self-healing fixes, running processes and the Nx docs.
  - It defaults to a "minimal" mode that hides workspace-analysis tools overlapping with skills.
  - Nx Console sets it up automatically in VS Code and Cursor. Claude Code needs manual configuration.
  - [Nx MCP reference](https://nx.dev/docs/reference/nx-mcp); [AI setup](https://nx.dev/docs/getting-started/ai-setup); [Enhance AI](https://nx.dev/docs/features/enhance-AI)
- **Sync generators:** these keep generated config in step with the project graph. They run via `nx sync`, `nx sync:check` can enforce them in CI, and Nx checks them before tasks such as build and serve.
  - The TS example is `@nx/js:typescript-sync`, which keeps tsconfig `references` matching actual imports.
  - The Python example is `@nxlv/python:pkg-sync` (see section 2).
  - [Nx: switch to workspaces/project references](https://nx.dev/docs/technologies/typescript/guides/switch-to-workspaces-project-references); [@nxlv/python README](https://cdn.jsdelivr.net/npm/@nxlv/python@23.0.0/README.md)
- **Self-Healing CI** (Nx Cloud) supports Bitbucket and Azure DevOps. A `.nx/SELF_HEALING.md` file gives it project context. — [Nx 23 release](https://nx.dev/blog/nx-23-release)

### Inferences
- For a small personal repo, the most useful features are the local cache, `affected`, inferred tasks and `nx graph`. Nx Cloud, workers (distributed CI), sandboxing, Conformance and Self-Healing CI are aimed at enterprise scale and are optional.
- Ultracache plus task-level affected (Nx 24) reduces the cost of getting `inputs` slightly wrong, which has historically been the main cache-correctness risk. It applies only where file-read tracking works. Whether that tracking covers non-JS tasks such as `uv run pytest` is unconfirmed (see Gaps).
- Nx has shipped a major roughly every 4 to 8 months, each removing deprecated APIs. Expect a migration every few months to stay current.

### Gaps
- The Nx 24 post does not say whether Ultracache's read-tracking is local or Nx Cloud-only, or whether it works for arbitrary shell commands such as Python.
- I did not find nx release changes specific to Nx 24, or the current Nx Cloud free-tier limits.

## 2. Python support: @nxlv/python vs official

### Takeaway
There is still **no official Nx Python plugin** as of Nx 24. Nx's own docs and release notes point to the community plugin `@nxlv/python`, which is actively maintained and supports uv and Poetry. The alternatives are hand-written `nx:run-commands` targets or writing your own small inference plugin, and Nx's docs use Python/uv as their worked example for that.

### Cited Findings
- **Nx's position:**
  - The multi-language page lists official plugins for Gradle, Maven and .NET. Python appears only as `@nxlv/python` marked "(Community)", alongside Go (`@nx-go/nx-go`) and Rust (`@monodon/rust`).
  - Without a plugin, a `project.json` can run commands such as `uv run pytest`, with caching.
  - The Nx 24 post repeats that Python is community-supported, and for other languages it suggests "having an agent write a plugin".
  - [Nx multi-language support](https://nx.dev/docs/features/multi-language-support); [Nx 24 release](https://nx.dev/blog/nx-24-release)
- **Official DIY path:** Nx's "add language support" guide builds a uv plugin.
  - `createNodes` globs `**/pyproject.toml` and reads `project.name`.
  - It infers `test` (`uv run pytest`, cached) and `build` (`uv build --out-dir dist`, `outputs: {projectRoot}/dist`, added only when a `[build-system]` table is present).
  - `createDependencies` maps `project.dependencies` names to workspace projects.
  - Caveats:
    - Hashing the root `uv.lock` reruns every Python project when any dependency changes.
    - uv's workspace member glob (for example `packages/*`) can claim the plugin's own directory and break it.
    - Set `NX_DAEMON=false` while developing, because the daemon caches plugin code.
    - The disk-caching helpers live in `@nx/devkit/internal`, which is unstable.
  - [Add language support](https://nx.dev/docs/kb/add-language-support.md)
- **@nxlv/python maturity (npm and GitHub, queried 2026-12-20):**
  - Latest version is 23.6.0 (2026-11-23), with 12 releases between Sep and Nov 2026.
  - The peer dependency is `@nx/devkit >=22.0.0`.
  - npm reports about 481k downloads in the last week.
  - The GitHub repo (lucasvieirasilva/nx-plugins) has 157 stars and 13 open issues, and was last pushed 2026-12-06.
  - It is maintained largely by one person (Lucas Vieira); inferred from the repo owner, not independently confirmed.
  - [npm registry](https://registry.npmjs.org/@nxlv/python); [GitHub repo](https://github.com/lucasvieirasilva/nx-plugins/blob/main/packages/nx-python/README.md)
- **@nxlv/python features:**
  - Generators:
    - `uv-project` and `poetry-project`. Options include linter, test runner, coverage, `publishable`, `--srcDir`, and `--buildSystem hatch|uv`.
    - `migrate-to-shared-venv`, `enable-releases`, `release-version`, and the `pkg-sync` sync generator.
  - Executors:
    - `add`, `update`, `remove` (with `--local <nx-project>` for workspace dependencies), `install`, `sync` and `lock`.
    - `build` (sdist or wheel, with locked versions, optionally bundling local dependencies), `publish`, `flake8` and `run-commands` (activates the venv).
    - `sls-deploy` and `sls-package` for Serverless.
  - uv projects default to ruff and Poetry projects to flake8.
  - nx release integration via `"versionActions": "@nxlv/python/release/version-actions"`.
  - [@nxlv/python README](https://cdn.jsdelivr.net/npm/@nxlv/python@23.0.0/README.md)
- **@nxlv/python setup:**
  - Install with `npm i -D @nxlv/python` and add `{ "plugin": "@nxlv/python" }` to `nx.json` `plugins`.
  - Poetry is the default. uv is detected automatically when a root `uv.lock` exists (a uv workspace). For uv without a workspace, set `"options": { "packageManager": "uv" }`.
  - [README](https://cdn.jsdelivr.net/npm/@nxlv/python@23.0.0/README.md)
- **Dependency inference (experimental):**
  - Since 21.3.0, an opt-in `inferDependencies: true` option scans Python source for local imports using tree-sitter in the Nx daemon. The README warns it may be slow on large repos.
  - The paired `pkg-sync` global sync generator (`"sync": {"globalGenerators": ["@nxlv/python:pkg-sync"]}`) adds missing local dependencies to `pyproject.toml` and relocks.
  - Global sync generators run only on `nx sync` or `nx sync:check`, and `applyChanges` applies only to task-level generators.
  - [README](https://cdn.jsdelivr.net/npm/@nxlv/python@23.0.0/README.md)
- **@nxlv/python limitations:**
  - In shared-venv mode, packages cannot have conflicting versions, and VS Code may resolve the wrong module when local packages share names.
  - Venv auto-activate is Poetry-only.
  - Local-dependency bundling is aimed at single-artifact deployments such as Lambda.
  - `publish --bundleLocalDependencies=false` needs the build folder.
  - [README](https://cdn.jsdelivr.net/npm/@nxlv/python@23.0.0/README.md)
- **Practitioner advice:** pin plugin versions exactly and upgrade them together with Nx. Without a plugin, "hand-written edges drift." — [OneEnv blog, Nov 5 2026](https://blog.oneenv.io/articles/nx-python-monorepo-guide-python-services-beside-typescript-apis)
- **Other plugins:** an older community `nx-python` plugin from hogarthww-labs exists, but its maintenance status was not checked. — [hogarthww-labs/nx-python](https://github.com/hogarthww-labs/nx-python)

### Inferences
- @nxlv/python major versions track Nx majors (20.x, 21.x, 23.x). The latest is 23.6 while Nx is on 24.1, so Nx 24 compatibility probably rests on the open `>=22` peer range, not an explicit 24 release. Check before running `nx migrate` to 24.
- For one FastAPI app plus maybe one shared Python lib, there are two reasonable paths:
  - (a) @nxlv/python with a root uv workspace.
  - (b) No Python plugin: a `project.json` in `apps/api` with `nx:run-commands` targets (`uv run pytest`, `uv run ruff check`, `uv run fastapi dev`) and hand-declared `inputs` and `outputs`.

  Option (b) has less lock-in and teaches more about how Nx works. Option (a) gives generators and graph edges for free.
- Python type checking (mypy or pyright) is not a built-in @nxlv target. It has to be added as a run-commands target.

### Gaps
- I found no explicit Nx 24 compatibility statement or 24.x release for @nxlv/python.
- I found no independent reviews of @nxlv/python's reliability in 2025-2026.
- The download count (about 481k a week) looks high relative to the stars and may include CI or mirror inflation.
- I found no evidence of Nx (Nrwl) planning an official Python plugin.

## 3. Workspace layout, tags/boundaries, project config, nx.json

### Takeaway
Modern Nx favors package-manager workspaces with TS project references and inferred tasks, configured through each tool's own files plus optional `project.json` overrides. `apps/` plus `libs/` (or `packages/`) remains the convention. Tags and `@nx/enforce-module-boundaries` constrain dependencies, but the ESLint rule only checks JS/TS imports.

### Cited Findings
- **TS setup:**
  - Nx 20 introduced a `ts` preset built on npm/pnpm/yarn `workspaces` plus TypeScript project references, intended to replace the older integrated setup with tsconfig path aliases.
  - Nx uses the root `workspaces` setting to discover projects, so projects aren't declared twice.
  - Path aliases and project references can't be mixed, so migrating an old repo requires a full refactor.
  - `@nx/js:typescript-sync` keeps `references` up to date.
  - [Switch to workspaces/project references](https://nx.dev/docs/technologies/typescript/guides/switch-to-workspaces-project-references); [New Nx experience for TS monorepos](https://nx.dev/blog/new-nx-experience-for-typescript-monorepos); [DEV: Nx 20 TS preset](https://dev.to/edbzn/nx-20-exploring-the-new-ts-preset-and-typescript-project-references-31hl)
- **Tags and boundaries:**
  - Projects carry tags such as `"tags": ["scope:shared", "type:ui"]`.
  - The `@nx/enforce-module-boundaries` ESLint rule uses `depConstraints` (`sourceTag` paired with `onlyDependOnLibsWithTags`), for example letting `type:app` depend on `type:feature`, `type:ui` and `type:util`.
  - Nx says `scope` is the most commonly used dimension.
  - For non-JS projects, the Conformance plugin's "Enforce Project Boundaries" rule checks the Nx graph during `nx conformance:check`. Conformance is part of the Enterprise plan.
  - There is also `@nx/oxlint/boundaries-plugin`.
  - [Enforce module boundaries](https://nx.dev/docs/features/enforce-module-boundaries); [Tag in multiple dimensions](https://nx.dev/docs/guides/enforce-module-boundaries/tag-multiple-dimensions); [Powerpack page](https://nx.dev/nx-enterprise/powerpack)
- **Config precedence:** inferred targets are the lowest priority. `targetDefaults` in `nx.json` and `project.json` override them. — [Add language support](https://nx.dev/docs/kb/add-language-support.md)
- **Nx 24 change:** `cache` in `targetDefaults` must be set on the executor key, not the target-name key. — [Nx 24 release](https://nx.dev/blog/nx-24-release)
- **Python named inputs:** define a named Python input covering sources, `pyproject.toml`, the lockfile, the Python version, the platform and relevant env vars. Declare explicit outputs, and disable caching for publish targets. — [OneEnv blog](https://blog.oneenv.io/articles/nx-python-monorepo-guide-python-services-beside-typescript-apis)
- **uv layout:** use one root `uv.lock`. Libraries are referenced via `[tool.uv.sources] mylib = { workspace = true }`. — [OneEnv blog](https://blog.oneenv.io/articles/nx-python-monorepo-guide-python-services-beside-typescript-apis); [Nx multi-language support](https://nx.dev/docs/features/multi-language-support)

### Inferences
- A suggested small-scale layout:
  - `apps/web` (PWA, with `package.json`)
  - `apps/api` (FastAPI, with `pyproject.toml`)
  - `libs/api-client` (generated TS client), optionally `libs/py-shared`
  - Root files: `package.json` (with `workspaces`), `pyproject.toml` plus `uv.lock` (uv workspace), `nx.json`
- Tag projects with a `lang:ts`/`lang:py` dimension and a `type:app|lib` dimension. Boundary enforcement only affects the TS side for free (ESLint/oxlint), so at small scale tags are mainly for documentation and `nx run-many --projects=tag:lang:py`.
- Put shared settings in `nx.json` `namedInputs` (for example a `python` input) and `targetDefaults` (`dependsOn: ["^build"]`, cache settings). Use `project.json` only where inference doesn't cover something, such as the Python app without a plugin.

### Gaps
- Two docs pages returned 404 (the TS monorepo feature page and project-dependency-rules), so the exact current wording on the apps/libs/packages layout and on `project.json` vs the `package.json` "nx" field could not be confirmed. Both have long been supported; this is from training knowledge, not verified for Nx 24.
- No free, official Nx boundary enforcement for Python projects was found.

## 4. Cross-language dependencies between TS and Python in the graph

### Takeaway
Nx builds edges from each toolchain's manifests (`pyproject.toml` dependencies and `[tool.uv.sources]` for Python, imports and `package.json` for TS). There is no automatic edge between a TS frontend and a Python API. Declare it with `implicitDependencies` and/or `dependsOn` on an OpenAPI-export target.

### Cited Findings
- **Edge sources:** dependencies come from Python `pyproject.toml` `dependencies` plus `[tool.uv.sources]`, Rust `Cargo.toml` paths, Gradle `project(...)` and .NET `ProjectReference`. These edges drive `affected`, task ordering and the graph, including cross-language deploy tasks. — [Nx multi-language support](https://nx.dev/docs/features/multi-language-support)
- **Python imports:** Nx does not infer Python dependencies from imports unless @nxlv's experimental `inferDependencies` is enabled. Edges otherwise come from a plugin or from `implicitDependencies`. Missing edges make `affected` skip projects, so verify with `nx show projects --affected`. — [OneEnv blog](https://blog.oneenv.io/articles/nx-python-monorepo-guide-python-services-beside-typescript-apis); [@nxlv README](https://cdn.jsdelivr.net/npm/@nxlv/python@23.0.0/README.md)
- **Recommended TS-to-Python contract pattern:**
  - Add an `export-openapi` target on the API.
  - Make a `generate-client` target in the TS client lib `dependsOn` it.
  - Add `implicitDependencies` so consumers are included in affected runs.
  - Commit the generated schema and fail CI on drift, so TS-only contributors don't need uv.
  - [OneEnv blog](https://blog.oneenv.io/articles/nx-python-monorepo-guide-python-services-beside-typescript-apis)
- **Contract drift is a real failure mode:**
  - In one write-up, a developer forgot to regenerate the frontend client and the web app crashed.
  - In another, there was no contract test in CI, so drift wasn't caught before deploy.
  - [Vinta: FastAPI + Next.js monorepo](https://vintasoftware.com/blog/nextjs-fastapi-monorepo); [DEV: GraphQL monorepo to FastAPI and React](https://dev.to/marusyaganza/from-a-graphql-monorepo-to-fastapi-and-react-the-coupling-changed-49eo)
- **Nx 24 `@nx-depends-on`:** e2e specs can use `@nx-depends-on` directives to declare what they test. — [Nx 24 release](https://nx.dev/blog/nx-24-release)

### Inferences
- For the flash-card app, the following chain gives correct `affected` and ordering across the language boundary:
  - `apps/api:export-openapi` (writes `openapi.json`)
  - then `libs/api-client:generate` (for example with openapi-typescript)
  - then `apps/web:build` (normal TS import edge to `api-client`)
  - Add `implicitDependencies: ["api"]` on `api-client`.
- A plugin can add edges automatically, so a small custom plugin with `createDependencies` is an alternative to hand edges. It is probably overkill at this scale.

### Gaps
- I found no first-party Nx docs example specifically for wiring a FastAPI OpenAPI export to a TS client.

## 5. Pitfalls and maintenance burden

### Takeaway
The main recurring costs are frequent breaking majors (with `nx migrate` helping but not covering everything), version lock-step across `@nx/*` and third-party plugins, cache correctness for non-JS tasks (lockfile invalidation, platform-specific wheels), and extra toolchain burden for single-language contributors. At small scale the overhead is real but manageable, and Nx's own partner blog says the setup only pays off when the languages change together.

### Cited Findings
- **Upgrades:**
  - Nx recommends updating one major at a time.
  - The `nx` and all `@nx/*` packages must share one version, so versions shouldn't be edited by hand.
  - [Nx advanced update](https://nx.dev/docs/guides/tips-n-tricks/advanced-update); [Keep Nx versions in sync](https://nx.dev:443/recipes/tips-n-tricks/keep-nx-versions-in-sync)
- **Upgrade cascades:** a developer upgrading an outdated Nx repo reported that a Node upgrade forced TypeScript and then ESLint upgrades. `nx migrate` handled dependencies "reasonably", but a webpack upgrade broke on undocumented config changes. This is a 2024 post, so older. — [r/javascript mirror](https://axebps-redlib.hf.space/r/javascript/comments/1cgsjpe/askjs_struggling_to_upgrade_an_outdated_nx/l21xsbr/?context=3)
- **Single-version policy:** because all projects share one set of dependencies, upgrading React meant upgrading every app at once, which turned into a coordinated freeze on feature work. — [Monorepo migration case study](https://nikhedonia.github.io/articles/monorepo-migration-nx-case-study)
- **Breaking-change churn:** Nx 24 removed 35 executors and several config helpers, and changed `dependsOn` semantics (`nx repair`). Nx 23 dropped Node 20 and renamed CLI flags. — [Nx 24 release](https://nx.dev/blog/nx-24-release); [Nx 23 release](https://nx.dev/blog/nx-23-release)
- **Nx's mitigations:** guided upgrades, `--multi-major-mode`, agentic migrations (skipped in non-interactive CI) and resumable migration steps. I found no independent evaluation of how well these work. — [Nx 23 release](https://nx.dev/blog/nx-23-release); [Nx 24 release](https://nx.dev/blog/nx-24-release)
- **Python cache pitfalls:**
  - A single `uv.lock` means any dependency bump invalidates every Python project's cache.
  - Native wheels are platform-specific, so remote cache hits can be wrong across OS or architecture.
  - Missing `outputs` makes a cache hit restore nothing useful.
  - [OneEnv blog](https://blog.oneenv.io/articles/nx-python-monorepo-guide-python-services-beside-typescript-apis); [Add language support](https://nx.dev/docs/kb/add-language-support.md)
- **CI advice:**
  - Run `uv sync --frozen`.
  - Cache uv's download directory under a key derived from `uv.lock`, separate from the Nx cache, and prune it with `uv cache prune --ci`.
  - Build per-service Docker images with `uv export --package`.
  - [OneEnv blog](https://blog.oneenv.io/articles/nx-python-monorepo-guide-python-services-beside-typescript-apis)
- **When to avoid it:** the setup pays off only when Python and TypeScript change together. Alternatives are separate repos with a published client, a Python-only uv workspace, or keeping Python outside the Nx graph. — [OneEnv blog](https://blog.oneenv.io/articles/nx-python-monorepo-guide-python-services-beside-typescript-apis)
- **Python friction:**
  - Most Python tooling is not designed around monorepos, so the architecture is unfamiliar to typical Python developers (older LSST note, about 2022).
  - Module-import and `sys.path` issues depend on where uvicorn runs.
  - [LSST SQR-075](https://sqr-075.lsst.io/); [FastAPI monorepo structure](https://adhdecode.com/debugging/fastapi/fastapi-monorepo-structure/)
- **Plugin lock-in:** a plugin-generated config depends on that plugin's executors. Nx's own removal of 35 executors in v24 shows that executor-based config is the part that churns, while inferred tasks plus plain commands are the forward path. — [Nx 24 release](https://nx.dev/blog/nx-24-release)

### Inferences
- Lock-in risk is lowest when targets are plain commands (`uv run ...`, `vite build`) that would work without Nx. Nx then only adds caching and orchestration, and removing it later is cheap.
- At small scale, the main maintenance cost is a periodic `nx migrate latest` every few months plus checking @nxlv/python compatibility. Enterprise concerns (distributed CI, Conformance, CODEOWNERS via Owners, single-version policy freezes) mostly don't apply.

### Gaps
- I found no 2025-2026 Reddit or HN threads specifically on Nx plus Python pain; searches returned mostly older or vendor content.
- The OneEnv blog is a single practitioner source, not independently corroborated.

## 6. Is "package-based" vs "integrated" still a distinction?

### Takeaway
Mostly no. Since Nx 20 the distinction has been de-emphasized in favor of a single workspaces-plus-project-references model with inferred tasks. Nx calls the old "integrated" style (path aliases) legacy, but it is still supported.

### Cited Findings
- As of Nx 20, the integrated vs package-based distinction is described as less relevant. The `ts` preset (workspaces plus project references) is meant to become the standard for new projects and replace the integrated setup. — [Nx: switch to workspaces/project references](https://nx.dev/docs/technologies/typescript/guides/switch-to-workspaces-project-references); [New Nx experience for TS monorepos](https://nx.dev/blog/new-nx-experience-for-typescript-monorepos)
- Path aliases and project references cannot coexist, so moving an old integrated repo is a full refactor. A third-party 2024 post said many framework plugins weren't yet compatible with project references; this is likely outdated by Nx 22-24. — [Nx guide](https://nx.dev/docs/technologies/typescript/guides/switch-to-workspaces-project-references); [DEV: Nx 20 TS preset](https://dev.to/edbzn/nx-20-exploring-the-new-ts-preset-and-typescript-project-references-31hl)
- The Nx 23 and 24 release posts don't mention the package-based or integrated terminology at all. — [Nx 23](https://nx.dev/blog/nx-23-release); [Nx 24](https://nx.dev/blog/nx-24-release)

### Inferences
- Older tutorials and blog posts (before 2024) that talk about "integrated monorepos", `tsconfig.base.json` path aliases, `workspace.json` or executor-heavy `project.json` files are outdated for a new repo. Start with `create-nx-workspace` using the TS/workspaces setup, or `nx init` in an existing pnpm/npm workspace.
- In a polyglot repo the distinction never applied to Python anyway: Python projects are discovered via `pyproject.toml` (plugin) or `project.json`.

### Gaps
- The current nx.dev concept page on this topic could not be fetched (404), so the exact current wording is unverified.
