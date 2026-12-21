# API changes are additive-only, enforced by oasdiff in CI

The service worker means a user's frontend can run several deploys behind the API, so a breaking API change can break clients that are still live. We evolve the API by expand/contract: add fields and endpoints, and remove them only after no client uses them. CI runs oasdiff to compare the PR's `openapi.json` against `main`'s, and it fails on breaking changes unless the PR is labelled `breaking-change`.

## Considered Options

- **URL versioning (`/api/v1`).** Rejected as too heavy for a solo project, because every changed endpoint would exist in two versions.
- **A client version header with a forced reload (`426`).** Kept in reserve as an escape hatch for an unavoidable break.
