# Turborepo and Alternative Monorepo Build Tools for Polyglot TypeScript + Python Repos (vs Nx), as of Dec 2026

## What is the current state of Turborepo, and how does it handle Python workspaces?

### Takeaway
Turborepo is at v2.11.x (v2.11.17, Dec 17 2026), and 3.0 deprecations are already announced. The big change for this repo is that Turborepo now has **experimental native uv workspace support** (`futureFlags.experimentalPythonWorkspaces`). It adds uv members to the package graph, maps lint/format/check/test/build to Ruff, mypy, ty, pytest and uv, and does zero-config cache hashing from `uv.lock`. Python therefore no longer needs `package.json` wrapper scripts. The older claim that "Turbo requires package.json scripts for every project" is out of date.

### Cited Findings
**Versions and releases**
- Latest is v2.11.17 (Dec 17 2026). v2.11.9 (Oct 16 2026) added managed toolchain provisioning in `turbo setup` (Node, pnpm, Yarn, Bun, uv/Python, Go, Rust) and a `turbo exec` command. It also added uv version requests, locked uv installs, managed Python interpreters, and uv workspace syncing from `uv.lock` — [releases.sh turborepo tracker](https://releases.sh/vercel/turborepo-releases.md)
- v2.11.12 (Nov 17) added experimental `turbo trace` for test selection and pnpm v13 lockfile support. v2.11.13–15 added `turbo trace why` and Cargo test selection. v2.11.16 (Dec 16) added an interactive task picker to `turbo run`. No 3.0 release has shipped yet — [releases.sh](https://releases.sh/vercel/turborepo-releases.md)
- Turborepo 2.9 (Mar 30 2026):
  - Time to first task is up to 96% faster (Vercel backend repo with 1,037 packages: 8.1s to 716ms).
  - `turbo query` (GraphQL over the package and task graphs) is now stable.
  - `turbo query affected` replaces `turbo-ignore`.
  - Circular *package* dependencies are now allowed, because validation moved to the task graph.
  - Experimental OpenTelemetry export and `--json` structured logs.
  - The daemon is no longer used.
  - Deprecations ahead of 3.0: `--parallel`, `--no-cache` replaced by `--cache=local:r,remote:r`, `--remote-only`, and others.
  — [Turborepo 2.9 blog](https://turborepo.dev/blog/2-9)
- Turborepo 2.10 (Jun 24 2026):
  - Graceful task shutdown (signals forwarded to tasks).
  - Deferred hashing: `"mode": "jit"` and `"mode": "dependencyOutputs"`, which uses a dependency's outputs as inputs.
  - `--affected` can now be combined with `--filter`.
  - Opt-in local cache eviction via `cacheMaxAge` and `cacheMaxSize`, which will likely become the default in 3.0.
  — [Turborepo 2.10 blog](https://turborepo.dev/blog/2-10)
- 2.8 added a shared local cache across Git worktrees — [turborepo.dev blog index](https://turborepo.dev/blog)

**Boundaries and watch mode**
- Boundaries is still actively developed:
  - v2.11.15 recognizes package-local ambient module declarations in tsconfig path-alias checks.
  - v2.11.9 brought boundaries performance work.
  - Circular dependency detection was added to boundaries checking.
  — [releases.sh](https://releases.sh/vercel/turborepo-releases.md)
- `turbo watch` improvements:
  - v2.11.9 activates managed tools in watch mode.
  - v2.11.11 discovers new workspace packages and debounces bursts of edits.
  - v2.11.12 no longer reruns every task after a watcher rescan.
  — [releases.sh](https://releases.sh/vercel/turborepo-releases.md)

**Native Python (uv) support (experimental)**
- Enable it with `futureFlags.experimentalPythonWorkspaces: true` in the root `turbo.json`. Requirements:
  - `uv` on PATH.
  - A root `pyproject.toml` that defines a uv workspace and has a `[tool.turbo].name`.
  - A root `uv.lock`. Turbo never creates or updates the lockfile; you run `uv lock` yourself.
  — [Turborepo Python guide](https://turborepo.dev/docs/guides/tools/python)
- Package model and task mapping:
  - Each uv member becomes a package-graph node (PEP 503-normalized name).
  - `build` maps to `uv build --package=<name>`.
  - Tools declared as dependencies are detected: Ruff gives lint and format, Black gives format, mypy/ty/Pyright give check, pytest gives test.
  - If no type checker is declared, `check` falls back to uv's bundled ty.
  - Commands run as `uv run --active --frozen --package <name> <tool> <dir>`.
  - Name collisions with JS packages are resolved with `--filter=python:<name>`.
  — [Turborepo Python guide](https://turborepo.dev/docs/guides/tools/python)
- Caching:
  - Hashes include the member's sources, internal dependency sources (for check and test), root uv and tool configs, uv/pip env vars, and the external dependency closure from `uv.lock`.
  - `.venv`, `__pycache__` and tool caches are excluded.
  - `format` is uncached.
  - Builds with a non-`uv_build` PEP 517 backend default to `cache: false`.
  - If Turbo can't resolve the uv or Python interpreter identity, implicit caching is disabled with a warning.
  - Extra env vars and inputs must be declared manually.
  — [Turborepo Python guide](https://turborepo.dev/docs/guides/tools/python)
- Custom uv-backed tasks also need the `experimentalTaskCommand` flag. It takes an argv array and runs without a shell — [Turborepo Python guide](https://turborepo.dev/docs/guides/tools/python)

**Remote cache**
- Vercel Remote Cache is "free to use on all plans, even if you do not host your applications on Vercel". Setup is `turbo login` then `turbo link`. Any HTTP server implementing the open Remote Caching API (OpenAPI spec, v8 endpoints) can be used self-hosted via `turbo login --manual`. Optional HMAC-SHA256 artifact signing is available (`remoteCache.signature: true` plus `TURBO_REMOTE_CACHE_SIGNATURE_KEY`) — [Turborepo remote caching docs](https://turborepo.dev/docs/core-concepts/remote-caching)

**Outdated claims**
- **OUTDATED:** moon's comparison page says Turborepo "requires `package.json` scripts to be defined for every project" — [moonrepo comparison](https://moonrepo.dev/docs/comparison). That was true before the uv flag, and it is still true if you don't enable the experimental flag.
- **OUTDATED:** a 2026 roundup describes Turbo as running non-JS via "package.json scripts, no native graph" — [pkgpulse](https://www.pkgpulse.com/guides/turborepo-vs-nx-vs-moon-build-tools-2026)

### Inferences
- For a pnpm + uv repo, Turborepo now covers both languages with very little config. The catch is that the Python side is behind experimental future flags, so expect churn before or at 3.0.
- The fallback pattern still works: give `apps/api` a tiny `package.json` with `"test": "uv run pytest"` and similar scripts. You then declare `inputs` (for example `**/*.py`, `pyproject.toml`, `../../uv.lock`) yourself.
- Turbo is still a *task runner over workspaces*. It doesn't infer file-level dependencies the way Pants or Bazel do.

### Gaps
- I couldn't find which exact version introduced `experimentalPythonWorkspaces`. The docs page doesn't say, and the releases tracker was only read up to around v2.11.8. It is likely 2.11.x (Oct–Dec 2026).
- I found no announced date for Turborepo 3.0.
- I didn't confirm when boundaries left experimental status.

## How does moon handle Python (toolchain, uv) and TypeScript? How mature is it?

### Takeaway
moon v3 made the Python, pip, poetry and uv toolchains **stable**. They were `unstable_*` in v1.30 through v2. moon also has first-class JavaScript and TypeScript toolchains (node, pnpm, bun, deno, typescript), plus Go, Rust, Ruby and .NET. It is the most language-agnostic tool in the "lightweight" tier. Its community is small, and the project has gone through frequent breaking majors (v1, then v2, then v3 within about two years).

### Cited Findings
**Toolchains**
- Current toolchains: go; javascript, bun, deno, node, npm, nub, pnpm, yarn, typescript; dotnet; python, pip, poetry, uv; ruby; rust. Dependencies between them: `uv`, `pip` and `poetry` require `python`, and `pnpm` requires `node`, which requires `javascript` — [moon toolchain config](https://moonrepo.dev/docs/config/toolchain)
- v3 stabilized the Python, Ruby and Nub toolchains:
  - The `unstable_` identifiers no longer resolve; `moon migrate v3` renames them.
  - The Python venv is recreated if the interpreter doesn't match `version`.
  - The toolchain plugin API changed, so v2 plugins must be rebuilt.
  - The CAS outputs cache, native file hashing and async graph building are now mandatory.
  - The daemon is on by default.
  - Config validation is strict.
  — [moon v3 migration guide](https://moonrepo.dev/docs/migrate/3.0)

**Python history**
- Python support and self-hosted remote caching first shipped in v1.30 — [moon v1.30 blog](https://moonrepo.dev/blog/moon-v1.30)
- uv support (`uv venv` and `uv sync` in place of `python venv` and `pip install`) arrived in v1.32 — [moon v1.32 blog](https://moonrepo.dev/blog/moon-v1.32)
- v2.3 added task tags, a CAS cache and native file hashing — [moon v2.3 blog](https://moonrepo.dev/blog/moon-v2.3)

**Versioning, remote cache and design**
- moon's sister tool proto is a version manager that supports pip, poetry and uv, among others — [proto docs](https://moonrepo.dev/docs/proto)
- moon's remote cache is free or paid (moonbase), and it can be self-hosted (v1.30+) — [moonrepo comparison](https://moonrepo.dev/docs/comparison); [moon v1.30 blog](https://moonrepo.dev/blog/moon-v1.30)
- moon's own comparison page still says its built-in toolchain doesn't cover Python, so Python runs "from PATH" — [moonrepo comparison](https://moonrepo.dev/docs/comparison). **OUTDATED:** superseded by v3 per the toolchain config page.
- Projects must be declared in `.moon/workspace.yml`, and tasks are defined in per-project `moon.yml`. This avoids the repeated package.json scripts problem — [moonrepo comparison](https://moonrepo.dev/docs/comparison)

### Inferences
- moon is the cleanest fit on paper for "TS + Python as equals". It manages tool versions through proto, sets up the venv with uv, and treats task inputs and outputs as first-class.
- The trade-offs are a smaller ecosystem than Nx or Turbo, fewer Stack Overflow and LLM-trained answers, and breaking-major churn. That is fine for learning, and riskier for a team that wants stability.

### Gaps
- I couldn't find the moon v3.0 release date. The migration page still calls it "upcoming", but the toolchain docs already list v3.0.0 toolchains.
- I found no community-size metrics (GitHub stars or downloads) from 2026 sources.

## When are Pants or Bazel justified, and what does adoption cost?

### Takeaway
Pants and Bazel are only justified when you need file-level dependency inference, hermetic sandboxes and fine-grained caching across large polyglot or native codebases, and when you can staff build-infrastructure ownership. For TS + Python specifically:
- Pants is strong on Python, but its JS/TS backend is still **experimental**.
- Bazel's rules_python has cross-platform wheel problems, and its JS sandboxing is leaky, according to a leading Bazel ecosystem figure (late 2025).

Neither makes sense for a small personal repo.

### Cited Findings
**Pants**
- Pants dev docs (2.33) say TypeScript support needs the **experimental** JavaScript and TypeScript backends enabled in `pants.toml`. TS runs via `tsc --build` at the project level — [Pants TS docs](https://www.pantsbuild.org/dev/docs/javascript/overview/enabling-typescript-support)
- Pants 2.28 (Sep 2025) made TypeScript targets work with JavaScript goals and improved TSX dependency inference — [Pants 2.28 blog](https://v2.pantsbuild.org/blog/2025/09/08/pants-2-28)
- A Pants Slack user on 2.26 was told TS builds weren't natively supported yet — [Pants community thread](https://chat.pantsbuild.org/t/29342300/does-anyone-have-a-build-file-they-could-share-for-a-typescr). The docs and this thread disagree on TS maturity.
- IBM published a case study of incrementally migrating a Python monorepo from Bazel to Pants, mapping each `py_library` to a Pants target — [IBM Developer](https://developer.ibm.com/blogs/case-study-incrementally-migrating-a-python-monorepo-from-bazel-to-pants/)

**Bazel**
- Alex Eagle (Aspect founder), writing around Nov 2025:
  - rules_python (pip-based) can only install packages for the host platform. A Mac-built lock can produce wrong-platform binaries for Linux Docker images.
  - uv-style lockfiles are the fix, with experimental support in aspect_rules_py.
  - Python rule sets are fragmented.
  - Bazel's symlink-forest sandbox "leaks" for JS tools, and the ESM `require` shim was never fixed.
  - The docs are neglected, and many rule sets are still 0.x.
  — [What's wrong with Bazel in 2025](https://alexeagle.github.io/bazel-in-2025.html)
- Nx (a competitor) points out that Bazel's JS support depends on rules_js and rules_ts, maintained by a single small vendor (Aspect) — [Nx vs Bazel](https://nx.dev/docs/guides/comparisons/nx-vs-bazel)

**Readiness criteria (OneUptime, Jul 2026)**
- Bazel needs staffed ownership of BUILD definitions, rules, toolchains, dependency fetching, IDE integration and platform support. Scripts that read host state must be redesigned, not wrapped, and it has the highest migration cost.
- Pants fits repos centered on its backends (Python, JVM, Go, shell, codegen). Unsupported workflows need plugins.
- There is "no universal threshold" of repo size. Adopt when duplicated work or implicit dependencies are measurable problems.
— [OneUptime readiness guide](https://oneuptime.com/blog/post/2026-07-28-monorepo-bazel-pants-nx-turborepo-readiness/markdown)

**Scale heuristic**
- Sourcegraph (2026) says a six-engineer JS/TS shop "drowns" in Bazel migration cost, while polyglot C++/Python/Go orgs are where Bazel pays off — [Sourcegraph](https://sourcegraph.com/blog/monorepo-build-tools)

### Inferences
- **Pants:** a reasonable choice for a Python-heavy org with a thin JS layer. TS-heavy repos will hit experimental edges.
- **Bazel:** for large polyglot or native orgs with a platform team. Learning value is high, but the learning curve consumes the project.

### Gaps
- I found no quantified adoption cost (engineer-months or dollars) for rules_js or rules_python in 2025–2026.

## Head-to-head trade-offs (Turbo vs Nx vs moon vs Pants vs Bazel)

### Takeaway
For a TS + Python repo:
- **Turbo:** least config, with Python native-but-experimental. Remote cache is free on Vercel and has an open, self-hostable API.
- **Nx:** richest ecosystem (generators, boundaries, affected, Nx Cloud). Python is community-only (`@nxlv/python`) or plain `project.json` targets.
- **moon:** stable first-party Python/uv plus TS, with a small community.
- **Pants/Bazel:** most correct caching, highest cost.

### Cited Findings
**Nx**
- Nx has no official Python plugin. Its multi-language page lists Gradle, Maven and .NET with Nx docs, and Python (`@nxlv/python`), Go and Rust as community plugins. "Nx doesn't need a plugin to run tasks for another language": any `project.json` gets caching and orchestration — [Nx multi-language support](https://nx.dev/docs/features/multi-language-support)
- `@nxlv/python` supports uv and Poetry, and auto-detects uv workspaces. Version 23.0.0 was seen — [@nxlv/python README](https://cdn.jsdelivr.net/npm/@nxlv/python@23.0.0/README.md)
- Nx's own plugin-authoring tutorial uses Python + uv as its example — [Nx add language support](https://nx.dev/docs/kb/add-language-support)
- Self-hosted Nx remote cache became **free for everyone** (update dated Mar 31 2025). It was previously a paid Powerpack feature, and Conformance and Owners moved into the Enterprise plan — [Nx Powerpack page](https://nx.dev/nx-enterprise/powerpack); [Evolving Nx](https://nx.dev/blog/evolving-nx). **OUTDATED:** the Nx 19-era docs say a Powerpack license is required.

**Remote caching options**
- Turbo: free Vercel cache, or self-hosted via the open API — [Turborepo docs](https://turborepo.dev/docs/core-concepts/remote-caching)
- Nx: Nx Cloud (free for OSS), or free self-hosted — [Nx Powerpack](https://nx.dev/nx-enterprise/powerpack)
- moon: moonbase or self-hosted — [moon v1.30](https://moonrepo.dev/blog/moon-v1.30)
- Bazel/Pants: Remote Execution API (REv2) backends. Eagle calls REv2 "chatty", with the v3 effort stalled — [Eagle](https://alexeagle.github.io/bazel-in-2025.html)

**Fit and correctness**
- Turbo is weaker when much of the work sits outside workspace packages or needs fine-grained non-JS toolchains. Nx gives an integrated platform but asks you to accept more workspace conventions — [OneUptime](https://oneuptime.com/blog/post/2026-07-28-monorepo-bazel-pants-nx-turborepo-readiness/markdown)
- Correctness for Turbo, Nx and moon depends on declared inputs, outputs and env vars. Turbo's uv mode warns that undeclared env vars or files can cause stale cache hits — [Turborepo Python guide](https://turborepo.dev/docs/guides/tools/python)

**Vendor-written comparisons (bias)**
- [monorepo.tools](https://monorepo.tools/compare) is maintained by the Nx team.
- [nx.dev/nx-vs-turborepo](https://nx.dev/docs/guides/comparisons/nx-vs-turborepo) is Nx's own page.
- [moonrepo.dev/comparison](https://moonrepo.dev/docs/comparison) is moon's own page.

### Inferences
| | Turborepo | Nx | moon | Pants | Bazel |
|---|---|---|---|---|---|
| Setup for TS+Py | Low (uv flag, experimental) | Low–Med (`project.json` or community plugin) | Low–Med (stable py/uv toolchain) | Med–High (TS experimental) | Very high |
| Python support | Native uv graph (experimental, late 2026) | Community / DIY | First-party stable (v3) | Excellent | rules_python, platform caveats |
| Caching granularity | Task-level, declared inputs | Task-level, inferred via plugins | Task-level, CAS | File/target-level, sandboxed | Action-level, hermetic |
| Remote cache | Free Vercel / self-host open API | Nx Cloud / free self-host | moonbase / self-host | REv2 | REv2 |
| Ecosystem / community | Large (Vercel) | Largest JS monorepo ecosystem | Small | Niche (Python/JVM) | Large but fragmented |
| Lock-in | Low (thin config over pnpm/uv) | Medium (generators, executors, Nx Cloud) | Low–Med | Med (BUILD files) | High (BUILD/Starlark) |
| Learning value | Task graphs, caching basics | Project graph, boundaries, generators, plugins | Polyglot toolchains | Dependency inference, hermeticity | Hermetic builds at scale |

The ratings in this table are my synthesis of the findings above, not sourced verdicts.

### Gaps
- I found no independent 2025–2026 benchmark comparing these tools on a TS + Python repo.
- Current Nx version and Nx Cloud pricing were not verified.

## Benchmarks and notable migrations (2025–2026)

### Takeaway
I found no credible independent benchmarks. The only well-attributed migration was Porsche Digital moving Turborepo to Nx, citing a 65% CI-time reduction with Nx Cloud. Vercel's own 2.9 numbers concern Turbo's startup overhead, not head-to-head performance.

### Cited Findings
- Porsche Digital tech radar: the Taycan team migrated from Turborepo to Nx, the 911 team is adopting, and Nx Cloud remote caching cut average CI build time by 65% — [Porsche tech radar](https://opensource.porsche.com/porschedigital-technology-radar/tools/nx/)
- Both vendors publish migration guides:
  - [Turborepo: migrating from Nx](https://turborepo.dev/docs/guides/migrating-from-nx) recommends incremental coexistence.
  - [Nx: from Turborepo](https://nx.dev/docs/kb/from-turborepo.md) says `nx init` generates `nx.json`.
- Turbo 2.9 startup benchmarks: 91% / 81% / 80% faster on Vercel repos with 1,037 / 132 / 6 packages — [Turborepo 2.9](https://turborepo.dev/blog/2-9)
- DEV.to posts claiming "Nx 17 to Turbo 2.0 cut build times 45%" and similar are self-reported, and some contain internal inconsistencies, so treat them as unreliable — [DEV example](https://dev.to/johalputt/we-ditched-nx-170-for-turborepo-20-and-cut-monorepo-build-times-by-45-3-month-retrospective-2pkm)

### Inferences
- Most of the measured gain in any migration comes from enabling remote caching and affected-only CI, not from the tool choice itself.

### Gaps
- I found no reliable 2025–2026 migration stories involving moon, Pants or Bazel for TS + Python repos specifically. IBM's Bazel-to-Pants case study is Python-only and undated in my notes.

## Is "no build orchestrator" (pnpm workspaces + uv workspaces + Makefile/just) viable for small repos?

### Takeaway
Yes. Sources advise delaying adoption until duplicated work is measurable. A two-app repo (PWA + FastAPI) gets little from caching. A justfile running `pnpm -r` and `uv run`, plus CI path filters, covers most needs. The main loss is learning value about task graphs and caching.

### Cited Findings
- No size threshold justifies a graph-aware build tool. It is warranted when "duplicated work and implicit dependencies are measurable problems" and the team can own the tool. Delay if you can't maintain another tool. Pre-orchestrator hygiene helps any future migration:
  - Pin tool versions.
  - Commit lockfiles.
  - Keep build outputs in known directories.
  - Make codegen explicit.
  - Use a single entrypoint for local and CI runs.
  — [OneUptime readiness guide](https://oneuptime.com/blog/post/2026-07-28-monorepo-bazel-pants-nx-turborepo-readiness/markdown)
- uv workspaces give a shared `uv.lock` across members, `[tool.uv.workspace]` member globs, and `{ workspace = true }` sources for cross-package deps — [pydevtools handbook](https://pydevtools.com/handbook/how-to/how-to-set-up-a-python-monorepo-with-uv-workspaces/)
- Turbo's uv mode reuses the same uv workspace layout and doesn't own the lockfile. Starting orchestrator-free and adding Turbo later is low-friction — [Turborepo Python guide](https://turborepo.dev/docs/guides/tools/python)
- Sourcegraph says small JS/TS teams pay disproportionately for heavyweight tools — [Sourcegraph](https://sourcegraph.com/blog/monorepo-build-tools)

### Inferences
**Small or personal scale (this flash-card PWA)**
- Simplest viable option: pnpm workspace + uv workspace + a justfile, with GitHub Actions `paths:` filters.
- Since the stated goal is learning Nx, Nx with `project.json` targets that wrap `uv run ...` (or `@nxlv/python`) teaches project graphs, `nx affected` and caching with minimal lock-in.
- Turborepo with the experimental uv flag is the lowest-config polyglot option today. It is worth trying as a contrast exercise.

**Team scale**
- Mostly-TS with some Python: Nx or Turbo plus remote cache (both have free self-host options).
- Python-heavy: Pants or moon.
- Large polyglot/native with a platform team: Bazel.

### Gaps
- I found no 2025–2026 sources specifically benchmarking or endorsing Makefile/just-only setups for TS + Python. This recommendation is inferred from the readiness guidance.
- Rush and Lage weren't researched in depth. Both are JS-only (Microsoft) and not relevant to Python, based on general knowledge rather than a verified source.
