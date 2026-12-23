# FastAPI Structure, Settings and Nx Targets for Python

## The app factory

`apps/api/src/flashcards_api/main.py` has no global `app`. It has a function that builds one:

```python
def create_app(settings: Settings | None = None) -> FastAPI:
```

Uvicorn calls it with `uvicorn --factory flashcards_api.main:create_app`. A factory gives you two things:

- **Importing has no side effects.** Nothing reads the environment until you call the function, so tests and tools can import the module freely.
- **Tests choose the config.** `create_app(Settings(environment="ci", database_url=...))` needs no environment variables.

### Routers and the `/api` prefix

Each feature gets a module with its own `APIRouter` (`health.py` declares `/health`). `main.py` mounts them all under one router with the `/api` prefix, so Caddy can forward paths unchanged (ADR-0001). FastAPI's built-in pages (`/docs`, `/redoc`, `/openapi.json`) ignore router prefixes, so `main.py` moves them under `/api` separately.

The route decorator does real work: `response_model=Healthy` makes FastAPI validate the success response and describe it in the OpenAPI schema. `responses={503: {"model": Unhealthy}}` only documents the failure. The endpoint returns the 503 as a raw `Response`, which FastAPI sends without validating. Later, the TypeScript client is generated from that schema.

### Dependencies and lifespan

An endpoint asks for what it needs in its signature. `session_factory: SessionFactory` makes FastAPI call `get_session_factory` and pass in the result, so the endpoint never looks up global state. Tests swap it with `app.dependency_overrides[get_session_factory]`, so the endpoint runs inside the test's transaction without knowing.

The engine lives as long as the app, so it is created in the factory. The **lifespan** function closes its connections at shutdown: code before its `yield` runs at startup, and code after it at shutdown.

### The `src` layout

The package is in `apps/api/src/`, not `apps/api/`. Python can only import it once it's **installed**, which `uv sync` does in editable mode. Tests therefore import it by its package name, as the server does, and can't pass just because they ran from a lucky folder. An editable install still points at your source files, so it won't catch files missing from a built wheel.

## Settings: fail at startup

`pydantic-settings` fills a class from environment variables and an optional `.env` file:

```python
environment: Environment = Field(default=...)
```

- **Required means no default.** If `ENVIRONMENT` is missing, the process exits with an error naming the field. A bad deploy then fails immediately, not on the first request that needs the setting.
- **`Literal` rejects typos.** `prodution` is an error, not a new environment.
- **Precedence:** constructor arguments, then environment variables, then `.env`. Railway's variables always beat a stray file.
- **`hide_input_in_errors=True`** keeps values out of validation errors. Those errors end up in logs, and settings include a database password.

`.env` is found relative to the **working directory**, so run the server from `apps/api`. The Nx target sets `cwd` for you.

## Structured logs

JSON logs let a log tool filter on fields (`level = error and environment = production`) without parsing sentences.

The catch is that your code isn't the only thing logging. Uvicorn uses Python's standard `logging` with its own handlers and plain-text format. `json_logging.py` removes those handlers and sends every logger, structlog or standard, through one JSON formatter.

Two things still print plain text: the `--reload` parent process, which only watches files and never calls the factory, and the traceback when settings are invalid, because logging isn't configured yet.

Uvicorn sets up its logging **before** it calls the factory, which is why our configuration wins. The test starts a real server process and parses every line, because an in-process test client never runs uvicorn and would miss this.

## Nx targets for Python

Nx has no built-in understanding of Python, so `apps/api/project.json` is hand-written. Each target wraps a command that also works alone:

| Target      | Command (from `apps/api`)                         | Cached |
| ----------- | ------------------------------------------------- | ------ |
| `lint`      | `uv run ruff check .` and `ruff format --check .` | yes    |
| `format`    | `uv run ruff format .`                            | no     |
| `typecheck` | `uv run basedpyright src tests alembic`           | yes    |
| `test`      | `uv run pytest`                                   | yes    |
| `serve`     | `uv run uvicorn --factory ... --reload`           | no     |
| `migrate`   | `uv run alembic upgrade head`                     | no     |

- **`inputs` decide when a cached result is stale.** The `python` named input covers every Python file in the project, both `pyproject.toml` files, `uv.lock`, `.python-version` and the CI workflow. It must match what the commands read: `ruff check .` reads the whole folder, so listing only `src` and `tests` would replay a pass while a new `alembic/` folder had errors. Leave out `uv.lock` and Nx would replay an old pass after a dependency upgrade.
- **`test` has two extra inputs**: `compose.yaml`, so changing the Postgres version reruns the tests, and the `TEST_DATABASE_URL` environment variable. Nx can't see inside the database, so anything else that changes there won't invalidate the cache.
- **`migrate` isn't cached** because its purpose is to change a database. Run it as `nx run api:migrate`, since `nx migrate` is a built-in command.
- **`outputs: []`** says the target writes no files, so Nx only stores its terminal output and exit code.
- **`format` isn't cached** because its purpose is to change files. Replaying its log would change nothing.
- **`serve` is `continuous`**: it never finishes, so Nx won't wait for it to exit.

## The CI workflow

`nx affected` compares two commits and runs targets only for projects that changed. Three details make it correct:

- **`fetch-depth: 0`** fetches full history. The default checkout has one commit, so there is nothing to compare with.
- **`nx-set-shas`** picks the base: the merge base for a PR, or the last commit that **passed** CI on `main` for a push.
- **No path filters.** A required check that is skipped by a path filter stays pending and blocks the merge. Here the workflow always runs, and Nx decides whether there is work.

The tests need Postgres, so the job declares a **service container**. GitHub starts it next to the job, waits for its health check to pass, and publishes it on `localhost:5432`, the same address Compose uses locally.

`uv sync --frozen` installs exactly what `uv.lock` says, but doesn't check that the lockfile matches `pyproject.toml`. That's why `uv lock --check` runs first.

## Key takeaways

1. **Use an app factory** so importing is free of side effects and tests control config.
2. **Validate settings at startup.** Failing early is cheaper than failing on a request.
3. **Capture third-party logs too**, or your JSON stream has plain-text holes.
4. **Wrong `inputs` give wrong cache hits.** List everything that can change the result.
5. **Test the failure path.** Break something on purpose and confirm the check goes red.

## Mini-quiz

1. What would go wrong if `main.py` had a module-level `app = create_app()`?
2. `ENVIRONMENT` is `production` on Railway, and someone ships a `.env` with `ENVIRONMENT=local`. Which wins?
3. Why does the logging test start a subprocess and not use `TestClient`?
4. You remove `uv.lock` from the `python` input, then upgrade FastAPI to a broken version. What does `nx test api` report?
5. Why is `format` not cached, while `ruff format --check` inside `lint` is?
6. What breaks if CI checks out with the default `fetch-depth`?

<details>
<summary>Answers</summary>

1. Importing the module would read settings, so any test or tool that imports it would crash without `ENVIRONMENT`.
2. `production`. Environment variables take priority over the `.env` file.
3. `TestClient` calls the app directly and never runs uvicorn, so uvicorn's own plain-text log lines would go unnoticed.
4. A cached pass. The hash doesn't include the lockfile, so Nx sees no change and replays the old result.
5. `format` exists to modify files, and a cache hit would skip that. The check only reads files, so the same inputs always give the same answer.
6. The base commit isn't in the clone, so `nx affected` can't work out what changed.

</details>
