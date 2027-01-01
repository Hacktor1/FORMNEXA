# Model thumbnail fallback — independent validation fix

This narrow fix is based on the last published Phase 1.9B commit (`07eab52`). It is deliberately separate from the local, unpublished Phase 1.9C and Phase 1.10 changes. It does not mark either phase complete.

## Finding

The original seed rows use `https://cdn.formnexa.dev/thumbs/<slug>.jpg`. The HTTPS hostname is already permitted by Next's image configuration. From the isolated validation environment, the origin hostname did not resolve and the proxied request returned HTTP 503. This does not establish the public CDN's definitive DNS/hosting status, but it does show the client should tolerate an unavailable origin. Previously, a non-null thumbnail could display a broken image, and unknown external hosts could trigger Next image configuration errors.

## Fix

- Keep Next image optimization for the configured HTTPS CDN.
- On image-load failure, show the existing neutral cube placeholder, not a fake preview.
- Preserve direct delivery for same-origin assets and their authorization/cache controls.
- Reject unsupported or ambiguous image sources without widening the optimizer's allowlist.
- Do not modify the seed data, publication behavior, storage, permissions, or CDN configuration.

## Validation

- Backend SQLite suite on the published baseline: 224 passed, 1 PostgreSQL-only test skipped.
- Frontend: 111 tests passed in 25 files; typecheck and lint passed.
- Production Next.js build passed.
- Real headless Chromium against a production Next.js server and a migrated isolated SQLite API: 3 browser tests passed (CDN 404 fallback across EN/CS, successful image response, existing public Explore/detail/navigation workflow). The existing optional GLB test was skipped because no published GLB fixture was configured.
- The CDN tests intercept browser image requests with deterministic error/success responses; they are not proof that the external CDN is configured.

## Remaining

The actual CDN deployment needs to be verified separately. Full scanner/ClamAV runtime, PostgreSQL, Docker, account workflow and the unpublished local changes remain pending. No user database or local project archive was touched.

## LAN builds without CDN access

Set `NEXT_PUBLIC_FORMNEXA_OFFLINE_THUMBNAILS=1` at web build time on networks where the seed CDN cannot resolve. Cards immediately render the neutral placeholder for that host and continue to load same-origin previews. Rebuild without the variable once DNS is available. Standard builds and CI keep the normal image and on-error behavior. This option does not modify DNS or stored URLs.
