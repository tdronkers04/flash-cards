# Vite's Dev Proxy and Nx Module Boundaries

## Vite in one minute

Vite does two different jobs:

- **`vite` (dev server)** serves each source file as a native ES module and transforms it on request. Editing a file replaces just that module in the browser (hot module replacement).
- **`vite build`** bundles everything into static files in `dist/`, with content hashes in the asset names.

The dev server exists only on your machine. In production, Caddy serves `dist/`. Anything you configure under `server` in `vite.config.ts` is therefore missing from the build.

Neither job checks types. Vite strips TypeScript syntax and moves on, so `typecheck` is a separate target that runs `tsc --noEmit`.

## The dev proxy

Locally there are two servers: Vite on port 5173 and the API on port 8000. To a browser, a different port is a different **origin**, so calling the API directly would need CORS headers and complicate cookies.

The proxy hides the second server:

```ts
server: {
  proxy: {
    "/api": { target: "http://127.0.0.1:8000", changeOrigin: false },
  },
},
```

```
browser ── /            ──> Vite :5173 ── serves the app
        └─ /api/health  ──> Vite :5173 ── forwards ──> API :8000
```

The browser only ever talks to `localhost:5173`. Production has the same shape, with Caddy in Vite's place (ADR-0001). The frontend can always call relative URLs such as `/api/health`, so it needs no API URL setting and one build works in every environment.

Two details keep the proxy close to Caddy:

- **The path is unchanged.** Many examples add a `rewrite` that strips `/api`. Our API owns that prefix, so stripping it would cause 404s.
- **The `Host` header is unchanged.** The shorthand `"/api": "http://127.0.0.1:8000"` also sets `changeOrigin: true`, which replaces `Host` with the target's address. We set it to `false` explicitly, so `Host` passes through as it does with Caddy.

If the API isn't running, Vite answers `/api` requests with a 502. That means "the proxy works, but nothing is behind it".

## Nx module boundaries

In a monorepo, every project's files are one relative import away. Without a rule, the web app could import another app's internals, and the two could no longer change separately.

`@nx/enforce-module-boundaries` is an ESLint rule that checks each import against Nx's project graph. It works on **tags**:

| Project | Tags                               | Declared in                     |
| ------- | ---------------------------------- | ------------------------------- |
| `web`   | `lang:ts`, `type:app`, `scope:web` | `nx.tags` in its `package.json` |
| `api`   | `lang:py`, `type:app`              | `project.json`                  |

The constraints in `eslint.config.mjs` say what each tag may depend on:

```js
{ sourceTag: "lang:ts", onlyDependOnLibsWithTags: ["lang:ts"] },
{ sourceTag: "type:app", onlyDependOnLibsWithTags: ["type:lib"] },
{ sourceTag: "scope:web", onlyDependOnLibsWithTags: ["scope:api-client"] },
```

A project must satisfy **every** constraint that matches one of its tags. `web` matches all three, so it may import only a TypeScript library tagged `scope:api-client`.

The `scope:` line is what narrows it to one project. Tags describe kinds of project, so `lang:` and `type:` alone would let `web` import any TypeScript library added later. The generated client must carry `scope:api-client` when it arrives, or lint will reject the import.

The rule also rejects relative imports into another project. Imports must use the package name, so they go through the package's public `exports`.

The rule needs the project graph. Plain `eslint .` skips it with a warning if Nx has never built the graph, for example on a fresh clone. `nx lint web` builds the graph first.

## Inferred targets

`apps/web` has no `project.json`. Nx plugins in `nx.json` look for config files and create the targets:

| Target      | Found from          | Command        |
| ----------- | ------------------- | -------------- |
| `lint`      | `eslint.config.mjs` | `eslint .`     |
| `typecheck` | `tsconfig.json`     | `tsc --noEmit` |
| `test`      | `vite.config.ts`    | `vitest run`   |
| `build`     | `vite.config.ts`    | `vite build`   |

The plugins also work out cache inputs and outputs, which we wrote by hand for Python. Run `pnpm nx show project web` to see the result.

Check those guesses. The inferred `typecheck` inputs used `production`, which our `nx.json` defines without test files, but `tsc` does check test files. A type error in a test replayed an old cached pass. `targetDefaults.typecheck.inputs` in `nx.json` now uses `default`, which includes them.

By default the Vitest plugin runs `vitest`, which stays open in watch mode in a terminal. `testMode: "run"` makes `nx test web` finish.

## Two workspaces, one folder

Both package managers used the glob `apps/*`. Adding `apps/web` broke every `uv` command, because uv expects a `pyproject.toml` in each matching folder. pnpm quietly ignores folders without a `package.json`. The uv workspace now lists `apps/api` by name.

## Key takeaways

1. **Make development look like production.** One origin in both means no CORS and no API URL setting.
2. **The dev proxy isn't shipped.** Production needs its own proxy.
3. **Vite doesn't check types.** Run `tsc` separately.
4. **Tags turn architecture into a lint error**, which is harder to ignore than a convention.
5. **Test a rule by breaking it.** A lint rule that was skipped looks the same as one that passed.

## Mini-quiz

1. The app works with `nx serve web`, but `/api/health` returns 404 when you host `dist/` on a plain static server. Why?
2. What would `rewrite: (path) => path.replace(/^\/api/, "")` break?
3. You see a 502 for `/api/health` on port 5173. What do you check first?
4. `web` imports a new TypeScript library tagged `lang:ts` and `type:lib`. Does lint pass?
5. `vite build` succeeds, but CI fails on a type error. How can both be true?
6. Why might plain `eslint .` pass on a fresh clone when `nx lint web` fails?

<details>
<summary>Answers</summary>

1. The proxy belongs to Vite's dev server and isn't part of the build. Production needs Caddy to forward `/api`.
2. The API would receive `/health`, but its routes live under `/api`, so it would return 404.
3. Whether the API is running on port 8000. Vite sends a 502 when it can't connect to the target.
4. No. It satisfies the `lang:` and `type:` constraints, but `scope:web` also requires `scope:api-client`.
5. Vite removes types without checking them. Only the `typecheck` target runs the type checker.
6. With no cached project graph, the boundary rule is skipped with a warning. Nx builds the graph before running lint.

</details>
