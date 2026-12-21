# Language-level workspaces and cross-language contracts in a TS + Python monorepo (late 2026)

Context: a small personal flash-card PWA with a FastAPI backend, built for learning. These notes cover the TypeScript and Python halves and the contract between them, independent of Nx or Turborepo. Research date: 2026-12-20.

## Python: uv workspaces, tooling, and virtualenv strategy

### Takeaway
uv workspaces are the default choice for a Python monorepo in 2026. You get a root `pyproject.toml` with `[tool.uv.workspace]`, one `uv.lock`, one root `.venv`, and editable members wired up through `tool.uv.sources` with `workspace = true`. For type checking, Astral's ty reached a stable 1.0 on 2026-12-01 and is now a credible alternative to mypy and pyright. Ruff and pytest usually live in the root dev group.

### Cited Findings
**uv workspaces (primary docs)**
- A workspace is "a collection of one or more packages, called workspace members, that are managed together." It is defined by `[tool.uv.workspace]` with `members` (required) and `exclude` (optional) globs. The root is itself a member. — [uv docs: Workspaces](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- "Each package defines its own pyproject.toml, but the workspace shares a single lockfile." `uv lock` covers the whole workspace. — [uv docs](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- `uv run` and `uv sync` target the workspace root by default. `uv run --package <name>` runs a command in a specific member. — [uv docs](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- A dependency on another member is declared normally and marked with `workspace = true` in `[tool.uv.sources]`. Workspace dependencies install as editable. Sources set at the root apply to all members unless a member overrides them. — [uv docs](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- uv enforces one `requires-python` for the whole workspace: the intersection of all members' values. — [uv docs](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- When not to use a workspace: members with conflicting requirements, or members that need separate virtual environments. In those cases uv suggests independent projects linked by `path` sources. That gives finer control but loses `uv run --package`. — [uv docs](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- The common layout is a root project plus libraries under a directory such as `packages/`. — [uv docs](https://docs.astral.sh/uv/concepts/projects/workspaces/)

**Single venv, shared dev tools (community guides)**
- A uv workspace typically puts all members into one `.venv` at the root, alongside one `uv.lock`. Members import each other as editable dependencies. — [kfchou: uv Monorepo Workspaces](https://kfchou.github.io/uv-monorepo); [danilchenko.dev](https://www.danilchenko.dev/posts/uv-workspaces-monorepo/)
- pytest and ruff usually go in a root dev dependency group. Guides show both `uv run --group dev pytest` and per-package runs such as `uv run --package api pytest`. — [kunalganglani.com (2026)](https://www.kunalganglani.com/blog/python-uv-workspace-monorepo.md); [dev.to/aws: 3 things I wish I knew before setting up a uv workspace](https://dev.to/aws/3-things-i-wish-i-knew-before-setting-up-a-uv-workspace-30j6)
- `ruff check .` and `ruff format .` run across the whole monorepo from the root. — [botmonster: How uv and Ruff untangled our monorepo](https://botmonster.com/coding/python-monorepo-uv-workspaces-ruff/)
- One example repo points each member's pyright/basedpyright config at the root venv with `venvPath = "../.."`. Sources on pyright-in-workspace setup are thin. — [kfchou](https://kfchou.github.io/uv-monorepo)

**Type checkers: ty vs mypy/pyright**
- Astral announced the ty beta on 2025-12-16. — [Astral blog: ty](https://astral.sh/blog/ty); [Simon Willison, 2025-12-16](https://simonwillison.net/2025/Dec/16/ty/)
- ty 1.0.0 was released on 2026-12-01 as "the first stable release." Astral says it is "ready to recommend ty for production use to all users." It passes 95% of the typing conformance suite, up from 29% at beta (mypy scores 57%). It has built-in support for Pydantic and pytest, `--fix`, diagnostic baselines (preview), and a VS Code extension with an LSP. Patch releases are limited to bug fixes; minor releases may add new type errors. — [newreleases.io mirror of ty 1.0.0 release notes](https://newreleases.io/project/pypi/ty/release/1.0.0). Caveat: this is a mirror, not Astral's own announcement page. [pydevtools handbook](https://pydevtools.com/handbook/topics/ty/) still calls ty beta and is probably stale.
- The ty docs claim "10x - 100x faster than mypy and Pyright" (home-assistant benchmark, no caching), with editor integrations for VS Code, PyCharm, and Neovim. — [ty docs](https://docs.astral.sh/ty/)

**Editor**
- The VS Code Python extension auto-detects a root `.venv`, so the interpreter usually needs no manual selection. — [pydevtools: configure VS Code for a uv project](https://pydevtools.com/handbook/how-to/how-to-configure-vs-code-for-a-uv-project/)
- One reported issue: selecting the `.venv` folder works where selecting `.venv/bin/python` does not. Workspace-member import resolution can be imperfect; workarounds are `python.analysis.extraPaths` or opening members in separate windows. — [astral-sh/uv#9637](https://github.com/astral-sh/uv/issues/9637); [pydevtools](https://pydevtools.com/handbook/how-to/how-to-configure-vs-code-for-a-uv-project/)
- PyCharm 2026.1 has a dedicated "Python workspaces" feature. — [JetBrains docs](https://www.jetbrains.com/help/pycharm/python-workspaces.html)

### Inferences
- For a flash-card app with one FastAPI service and perhaps one shared library (for example `packages/core` or `packages/evals`), a uv workspace with a single root `.venv` is the simplest fit. Separate venvs only make sense if members have conflicting dependencies, which is unlikely here.
- Using the src layout (`apps/api/src/<pkg>`) together with editable workspace installs means tests import the installed package, not files picked up by CWD luck. This follows from members being installed editable.
- ty 1.0's stability and its built-in Pydantic support make it reasonable for a learning project. pyright/basedpyright remains the conservative choice if ty misbehaves. mypy is now the slowest and least spec-conformant of the three by the cited numbers.
- In an Nx/Turborepo setup, run Python tasks with `uv run --package <member> <cmd>` so the orchestrator sees per-package targets while uv manages the one environment.

### Gaps
- No primary-source comparison of uv vs Poetry, Pants, or hatch for monorepos was gathered in this pass. Background knowledge (unverified here): Poetry has no native workspace/single-lockfile model; Pants is a full build system, heavy for a small repo; hatch has environment management but less monorepo focus.
- `uv sync --all-packages` was not confirmed from the fetched workspace page. Check the uv CLI reference.
- No authoritative source covered ruff config inheritance (`extend = "../../pyproject.toml"`) or pytest `--import-mode=importlib` / `testpaths` across members. Both are commonly recommended but unverified here.
- ty's handling of uv workspaces (multi-root discovery) was not documented in the sources fetched.

## TypeScript: package manager, catalogs, references vs aliases, internal packages

### Takeaway
pnpm remains the strongest choice for JS workspaces: pnpm 11 in April 2026, then pnpm 12, a Rust rewrite, in Sept 2026. Its catalogs put shared versions in `pnpm-workspace.yaml`. TypeScript 7.0, the native Go port, has been stable since 2026-07-08. It is 8-12x faster, removes `baseUrl` and `moduleResolution: node`, and ships no API yet, so typescript-eslint still needs TS 6. For a small repo, "just-in-time" internal packages, which export `.ts` source, are the lowest-friction pattern. Prefer workspace packages plus `exports` (optionally with `customConditions` for live types) over `paths` aliases.

### Cited Findings
**Package managers**
- pnpm 11 (RC covered April 2026) keeps isolated `node_modules` and content-addressable storage, adds SBOM generation, and is reported to require Node 22+. — [InfoQ: pnpm 11 RC](https://www.infoq.com/news/2026/04/pnpm-11-rc-release/)
- pnpm 12 (InfoQ, 2026-09-03) is a native Rust rewrite that keeps pnpm 11's commands, settings, lockfile format, and node_modules layout. Clean install dropped from 8.2s to 5s and warm repeat install from 472ms to 15ms. Breaking changes: `--resolution-only` is replaced by `pnpm peers check`, and unknown keys in `pnpm-workspace.yaml` are now reported. At launch the npm `latest` tag still pointed to pnpm 11. — [InfoQ: pnpm 12 Rust](https://infoq.com/news/2026/09/pnpm-12-rust)
- Comparisons rate pnpm's workspace support as more mature than Bun's ("Bun workspaces are functional but less mature"). Speed benchmarks between them are inconsistent. — [pkgpulse: pnpm vs bun 2026](https://www.pkgpulse.com/guides/pnpm-vs-bun-2026); [deployhq (2026)](https://deployhq.com/blog/choosing-the-right-package-manager-npm-vs-yarn-vs-pnpm-vs-bun)

**pnpm catalogs (primary docs)**
- Catalogs define version ranges as reusable constants in `pnpm-workspace.yaml`. There is a default `catalog:` and named `catalogs:` referenced as `catalog:<name>`. They work in dependencies, devDependencies, peerDependencies, and overrides. — [pnpm docs: Catalogs](https://pnpm.io/catalogs)
- `catalogMode` / `catalog.mode` options: `manual` (default), `strict` (every added dependency saved as `catalog:`, out-of-range versions fail), and `prefer`. `pnpm add --save-catalog` writes to the catalog. `pnpm publish` replaces `catalog:` with real ranges. `catalog.unused: prune` replaces the deprecated `catalogPrune`, which pnpm 13 no longer reads. — [pnpm docs](https://pnpm.io/catalogs)

**TypeScript 7 (primary)**
- Released 2026-07-08. Full builds are typically 8-12x faster (vscode: 125.7s to 7.51s with `--checkers 8`), with lower memory use. — [TS blog: Announcing TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
- New defaults: `strict: true`, `module: esnext`, `types: []`, `rootDir: ./`, `noUncheckedSideEffectImports: true`. Removed: `baseUrl`, `moduleResolution: node/node10/classic` (use `bundler` or `nodenext`), `target: es5`. `paths` must now be relative to the project. — [TS blog](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
- Project references and `--build` work, and the new `--builders` flag builds referenced projects in parallel. — [TS blog](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/); [TS blog: Progress Dec 2025](https://devblogs.microsoft.com/typescript/progress-on-typescript-7-december-2025)
- "TypeScript 7.0 ... does not ship with an API", and a new API is expected in 7.1. typescript-eslint still needs the 6.0 API, available via `@typescript/typescript6` (a `tsc6` binary). Vue, Svelte, Astro, and Angular template checking should stay on TS 6. Recommended path: adopt 6.0 first, fix deprecations, then move to 7. — [TS blog](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
- Reported incompatibility: Hey API crashed on startup with TS 7.0.2 installed, and installing TS 5 fixed it. — [apidog: best OpenAPI TS client generators](https://apidog.com/blog/best-openapi-typescript-client-generators/) (third-party, not verified)

**Internal packages (Turborepo docs, applies regardless of orchestrator)**
- Just-in-Time: `exports` points at `.ts` source and there is no build step. "A library that is being transpiled by its consumer cannot use the compilerOptions.paths configuration"; use Node subpath imports (`#foo`) instead (TS 5.4+). It can't be cached by the orchestrator, and consumers must be bundlers or TS-aware tools. — [Turborepo docs: Internal Packages](https://turborepo.dev/docs/core-concepts/internal-packages)
- Compiled: the package builds itself with `tsc` into `dist`, and outputs are cacheable. Most packages should use `tsc` rather than a bundler. Publishable: the most configuration, with changesets recommended. — [Turborepo docs](https://turborepo.dev/docs/core-concepts/internal-packages)

**Project references vs path aliases vs live types**
- Nx moved from root `paths` aliases to package-manager workspaces plus TS project references, citing "slowness, memory issues and editors not being able to properly resolve symbols" at scale. The cost is hand-maintaining each tsconfig's `references`, though Nx automates this. — [Nx blog: new Nx experience for TS monorepos](https://nx.dev/blog/new-nx-experience-for-typescript-monorepos); [Nx docs: switch to workspaces + project references](https://nx.dev/docs/technologies/typescript/guides/switch-to-workspaces-project-references)
- "Live types" pattern: a user-defined condition in `package.json#exports` (pointing at source) plus `customConditions` in tsconfig gives jump-to-source editing without builds. Colin McDonnell's comparison notes it doesn't work with the project-references variant. Vitest must be configured with the same condition (`resolve.conditions`). — [colinhacks/live-typescript-monorepo](https://github.com/colinhacks/live-typescript-monorepo); [Nx docs: testing without building dependencies](https://nx.dev/docs/technologies/test-tools/vitest/guides/testing-without-building-dependencies)
- Dissent: Turborepo's creator argues "you might not need TypeScript project references" for app-centric repos. — [gist manzt](https://gist.github.com/manzt/222c8e8f4ed35e74514eb756e4ba09bc)

### Inferences
- For one PWA app plus one or two small shared packages (for example a generated `api-client` and shared `tsconfig`), the JIT internal-package pattern is enough: Vite transpiles them, and there is nothing to cache or build. Project references pay off mostly at a larger scale or when using Nx's TS plugin, which syncs them automatically.
- `paths` aliases are effectively deprecated as a cross-package linking mechanism. `baseUrl` is gone in TS 7, and JIT packages can't use `paths` anyway. Use `workspace:*` dependencies plus `exports`.
- If adopting TS 7 now, keep `@typescript/typescript6` around for typescript-eslint, or use Biome (no TS API dependency) to sidestep the problem. Check that the chosen OpenAPI generator runs under TS 7.
- Use a pnpm catalog even in a small repo for `typescript`, `vite`, `vitest`, and `react`. It is a cheap way to learn the pattern and prevents version skew between the app and shared packages.

### Gaps
- No primary source fetched on shared tsconfig/eslint/biome config packages (for example `packages/tsconfig` exporting `base.json`), ESLint flat config in monorepos, or Biome monorepo support (Biome 2 nested configs). These are commonly used but unverified here.
- No primary source on Vitest workspace/`projects` config (Vitest 3+ replaced `vitest.workspace` with `test.projects`). This is background knowledge only.
- pnpm 11's specific config changes (for example settings moved into `pnpm-workspace.yaml`, `minimumReleaseAge` defaults) were not confirmed from primary release notes.
- npm/yarn workspaces were not researched in depth. They lack catalogs (yarn has a catalogs plugin, unverified).

## Cross-language contracts: FastAPI OpenAPI to TypeScript

### Takeaway
The standard 2026 pattern runs FastAPI → exported `openapi.json`, committed → codegen into a TS package → CI drift checks (regenerate, then `git diff --exit-code`). For generator choice: openapi-typescript (+ openapi-fetch) if you only need types, Hey API for a thin typed SDK (FastAPI's docs feature it), Orval for TanStack Query hooks, Zod, and MSW. Kubb is the heaviest. Protobuf/Connect and direct Pydantic→TS converters are possible, but they're unnecessary for a single FastAPI backend.

### Cited Findings
**FastAPI official guidance**
- FastAPI docs name Hey API as "a purpose-built solution, providing an optimized experience for the TypeScript ecosystem" (`npx @hey-api/openapi-ts -i http://localhost:8000/openapi.json -o src/client`). OpenAPI Generator is the multi-language option. FastAPI emits OpenAPI 3.1, so tools must support 3.1. — [FastAPI: Generating SDKs](https://fastapi.tiangolo.com/advanced/generate-clients/)
- Use `tags` to group operations into services. Use `generate_unique_id_function` (for example `f"{route.tags[0]}-{route.name}"`) to avoid verbose names like `createItemItemsPost`. Optionally post-process `openapi.json` to strip tag prefixes before codegen. — [FastAPI docs](https://fastapi.tiangolo.com/advanced/generate-clients/)

**Generator comparison**
- openapi-typescript produces a single types file (~2.4MB in the benchmark) and pairs with `openapi-fetch`, with no TanStack Query or Zod output. Hey API produces ~16 files including `sdk.gen.ts` and a bundled fetch client, and offers TanStack Query and Zod plugins. Orval has built-in TanStack Query, Zod, and MSW, but its default fetch client doesn't throw on 4xx/5xx. Kubb generates one file per operation (~3,877 files), and the author doesn't recommend it as a first choice. — [nyaomaru, dev.to (2026)](https://dev.to/nyaomaru/which-openapi-codegen-should-you-choose-openapi-typescript-vs-hey-api-vs-orval-vs-kubb-100p)
- 2025 benchmark generation times: openapi-typescript ~1.5s, Hey API ~8.0s, Orval ~5.5s, Kubb ~18.1s. Results vary heavily by spec and machine. — [pagopa DX benchmark](https://pagopa.github.io/dx/docs/articles/benchmark-openapi-gen); [apidog](https://apidog.com/blog/best-openapi-typescript-client-generators/)
- Hey API is still 0.x (0.99.0 in the apidog run), so breaking minor releases are possible. — [apidog](https://apidog.com/blog/best-openapi-typescript-client-generators/)

**Keeping in sync (drift checks)**
- Export the spec without starting a server via `app.openapi()` in a small Python script; FastAPI has no built-in export command. — [doctave: export OpenAPI from FastAPI](https://dev.to/doctave/export-an-openapi-specification-from-your-fastapi-app-5363)
- Two-step CI pattern: (1) `validate:openapi` diffs the live spec against the committed `shared/openapi.json`; (2) `validate:codegen` reruns codegen, then `git diff --exit-code` on the generated directory. The layout is `backend/`, `frontend/`, `shared/`. — [nicolas_vbgh: The Python-TypeScript Contract (2026)](https://dev.to/nicolas_vbgh/the-python-typescript-contract-3a8d)
- The fynd project commits both `openapi.json` and generated TS, with CI drift checks per client and one update script that regenerates all derived artifacts. — [fynd clients README](https://docs.rs/crate/fynd/0.75.2/source/clients/README.md)
- Some setups automate regeneration with editor/agent hooks so the spec "never drifts." — [classmethod (2026)](https://dev.classmethod.jp/en/articles/fastapi-openapi-auto-generation-claude-code-hooks/)

### Inferences
- For this project: add a `scripts/export_openapi.py` (uv) that writes `packages/api-client/openapi.json`, then codegen in `packages/api-client` (JIT package). In an orchestrator, model "api-client:generate" as depending on the Python app's sources, so a backend change invalidates the client. CI runs export plus generate, then `git diff --exit-code`.
- Committing the generated client (rather than generating at build time) makes API changes visible in PR diffs, which is a good teaching aid. It also lets the frontend build without a Python toolchain.
- openapi-typescript + openapi-fetch is the smallest learning surface. Hey API is the FastAPI-endorsed middle ground. Orval suits you if you plan to use TanStack Query heavily in the PWA.
- Protobuf/Connect adds a second schema language and toolchain, which is overkill for one REST backend. JSON Schema from Pydantic (`model_json_schema()`) is useful for non-HTTP contracts, such as shared eval fixtures or LLM structured outputs.

### Gaps
- No source fetched on pydantic-to-typescript / pydantic2ts maintenance status in 2026, or on Connect-Python maturity.
- No source on breaking-change detection tools (for example oasdiff) for OpenAPI in CI.
- Did not verify whether Hey API's TS 7 crash is fixed in current releases.

## Repo hygiene: root config, editor, git hooks, env vars

### Takeaway
Keep one root for each ecosystem (`pyproject.toml` + `uv.lock`, `package.json` + `pnpm-workspace.yaml` + `pnpm-lock.yaml`), one root `.venv`, and one git-hook runner. prek, a Rust drop-in for pre-commit with native monorepo/workspace support, is the 2025-2026 upgrade path for pre-commit users. Lefthook is the common JS-side alternative, but it was not researched here.

### Cited Findings
- prek is a Rust reimplementation of pre-commit, described as a drop-in replacement (existing `.pre-commit-config.yaml` works), "about 10x faster" with half the disk space. Some docs say only "multiple times faster", so the exact figure is unverified. — [j178/prek](https://github.com/j178/prek); [docs.rs prek](https://docs.rs/prek)
- prek has "built-in support for workspaces (or monorepos), where each subproject can have its own .pre-commit-config.yaml," with concurrent execution. It supports `prek run --directory <dir>` and a native `prek.toml` format. Full parity with pre-commit is incomplete for some languages and subcommands. — [prek README v0.4.8](https://raw.githubusercontent.com/j178/prek/v0.4.8/README.md); [docs.rs prek 0.5.x](https://docs.rs/prek)
- VS Code auto-detects the root `.venv`. PyCharm 2026.1 adds Python workspace support. — [pydevtools](https://pydevtools.com/handbook/how-to/how-to-configure-vs-code-for-a-uv-project/); [JetBrains](https://www.jetbrains.com/help/pycharm/python-workspaces.html)
- pnpm 12 can provision runtimes and package managers per project, and reports unknown `pnpm-workspace.yaml` keys. — [InfoQ](https://infoq.com/news/2026/09/pnpm-12-rust)

### Inferences
- prek with one root config gives a single hook runner covering ruff, ty, biome/eslint, and a fast "openapi drift" local hook. It installs via `uv tool install prek`, so it needs no Node, which suits a Python-plus-TS repo.
- Commit `.vscode/settings.json` and `extensions.json` pointing `python.defaultInterpreterPath` at `${workspaceFolder}/.venv`, and recommend the ruff, ty, and biome/eslint extensions. Use a multi-root `.code-workspace` only if per-member import resolution breaks.
- `.gitignore` should cover `.venv/`, `__pycache__/`, `.ruff_cache/`, `node_modules/`, `dist/`, `.env*` (but commit `.env.example`), and the orchestrator cache (`.nx/cache` or `.turbo`).

### Gaps
- Lefthook's monorepo features and a prek vs lefthook vs husky comparison were not found in this pass.
- No authoritative source gathered on env var strategy: per-app `.env` vs root, `pydantic-settings` for FastAPI, or Vite's `VITE_` prefix exposure rules. All are background knowledge only.
- No vetted open-source TS + Python (FastAPI + Vite) monorepo example was fetched. The Vinta Software Next.js + FastAPI template appeared in search ([vintasoftware.com](https://www.vintasoftware.com/blog/nextjs-fastapi-monorepo)) but was not reviewed.
