# Single origin via a Caddy web service that proxies the API

The PWA and the API must share one origin so that first-party cookie sessions and service-worker scope stay simple. On Railway we run two services: a public `web` service (Caddy) that serves the built PWA and reverse-proxies `/api/*` to a private `api` service (FastAPI) over Railway's private network. The API has no public domain.

## Considered Options

- **One service where FastAPI serves the static PWA.** Rejected because every frontend change would redeploy the API, and the two apps would be coupled at runtime.
- **Two public domains with CORS.** Rejected because it breaks the single-origin requirement and makes cookie sessions harder.

## Consequences

- Every API route lives under `/api`, and the API must trust Caddy's forwarded headers to see the real client IP and scheme.
- The service worker must not cache `/api/*` responses by default, because they share the origin with static assets.
