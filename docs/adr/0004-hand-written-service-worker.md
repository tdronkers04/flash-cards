# Hand-written service worker via vite-plugin-pwa injectManifest

The service worker is our own TypeScript file (`apps/web/src/sw.ts`) built with Workbox modules. `vite-plugin-pwa` runs in `injectManifest` mode and only injects the precache list. We chose it over `generateSW` because offline-first sync will need custom worker logic, and because understanding the service-worker lifecycle is a learning goal of this project.

## Consequences

- Precaching, navigation fallback and the rule that `/api/*` is never cached (ADR-0001) are code we maintain, not plugin config.
- Update behaviour (`skipWaiting`, prompting the user to reload) is an explicit decision we make in code.
