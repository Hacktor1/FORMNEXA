# Security — FORMNEXA (PHASE 0 closed · PHASE 1 Model Library)

Scope: the FastAPI API, the Next.js web app, the Docker image and the
configuration. This page describes the **verified baseline**; it is not a
complete security certification. The audit report is
[`docs/AUDIT_FIX_REPORT.md`](AUDIT_FIX_REPORT.md) and the final run results are
in [`REPORT.md`](../REPORT.md).

## Principles

1. **Fail closed in production and staging.** Missing or obviously unsafe
   secrets are a startup error, not a runtime surprise. Staging is
   production-like and gets the same hard guards.
2. **Explicit allow-lists.** CORS is configured from `CORS_ORIGINS`; a
   wildcard is rejected in production and staging.
3. **No real secrets in the repository.** `.env` is ignored; `.env.example`
   contains placeholders only.
4. **Least privilege in the container.** The API runs as a non-«redacted:secret-source» (`appuser`)
   and does not run as root.
5. **Migration before traffic.** When `RUN_MIGRATIONS=true`, Alembic runs
   before uvicorn starts, so the API does not serve requests against an old
   schema.

## Configuration

| Variable | Required | Rules |
| --- | --- | --- |
| `APP_ENV` | Yes | One of `development`, `test`, `staging`, `production`. `development`/`test` allow an ephemeral `SECRET_KEY` and the SQLite fallback. `staging`/`production` enforce the hard guards: PostgreSQL required, `SECRET_KEY` >= 32 characters, a unique database password >= 16 characters, and no wildcard CORS. |
| `SECRET_KEY` | Yes in production/staging | At least 32 characters. It must not be one of the exact `_PLACEHOLDER_SECRETS` set: `change-me-in-production`, `change-me`, `changeme`, `secret`, `your-secret-key`, `change...tion`, `change...only`, `change...ring`. In `development`/`test` it is generated with `secrets.token_urlsafe(48)` when absent; staging never generates one. |
| `DATABASE_URL` | Yes in production/staging | PostgreSQL only in hardened environments. The password must be non-empty, at least 16 characters, and not one of the exact `_DEFAULT_DB_PASSWORDS` set: `change-me`, `changeme`, `password`, `postgres`, `formnexa`, `change...only`, `change...ring`. SQLite is rejected. |
| `CORS_ORIGINS` | Recommended | Comma-separated explicit origins. In production/staging it must not contain `*`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Optional | Positive integer. `1440` (24 hours) is the example; it is not a secret. |
| `RUN_MIGRATIONS` | Docker/entrypoint | `true` runs `alembic upgrade head` before the server. |

`.env.example` is a template. It contains no working credentials. The
repository ignores `.env` and all `.env.*` files except `.env.example`
(see `.gitignore`).

The exact placeholder sets live in `apps/api/app/core/config.py`. This page is
a mirror of those sets. `test_security_docs_list_all_configured_placeholders`
fails if a set member is missing from this page or if a placeholder
value from an earlier draft returns. `test_production_rejects_every_placeholder_secret`
and the equivalent database-password test parametrize over the same sets and
verify that each value is actually rejected.

### Frontend API URL

`API_BASE_URL` is a server-side Next.js variable. It is read by
`apps/web/lib/api.ts` in server components and is intentionally not a
`NEXT_PUBLIC_*` value: the internal API address must never be embedded in
the client JavaScript. Local development uses
`http://127.0.0.1:8000`. If the web app runs as a container on the same
Compose network, override it with the service name (for example
`http://api:8000`). The current Compose file runs the API only, so the
`127.0.0.1` value in `.env.example` is the documented local default.

## Production guards

`apps/api/app/core/config.py` validates settings when
`APP_ENV` is `production` or `staging`:

- `SECRET_KEY` must be at least 32 characters and must not be one of the
  exact placeholder set listed above.
- The database URL must use a supported scheme (`postgresql`,
  `postgresql+psycopg`, `postgresql+psycopg2`); SQLite is rejected in
  hardened environments.
- The database password must be non-empty, at least 16 characters, and must
  not be one of the exact default-password set listed above.
- `CORS_ORIGINS` must not contain `*`.

The ephemeral-secret generation path is limited to `development` and
`test`; staging with an empty key is rejected instead of silently getting a
per-process key. `ACCESS_TOKEN_EXPIRE_MINUTES` must be a positive integer.

`RequestIDMiddleware` and the CORS middleware are configured from the same
allow-list; there is no separate permissive middleware path.

## Verification performed

| Check | Command / method | Result |
| --- | --- | --- |
| Missing `SECRET_KEY` in production | `Settings(app_env="production", secret_key="", database_url=PROD_DB)` | `ValidationError` |
| Short `SECRET_KEY` | `Settings(..., secret_key="too-short", ...)` | `ValidationError` |
| Every placeholder secret | Parametrized over `_PLACEHOLDER_SECRETS` | Each value raises `ValidationError` |
| Placeholder `SECRET_KEY` from `.env.example` | Container/test run with the template value | `ValidationError` |
| Default/placeholder DB password | `...:password@...` / `...:change...only@...` | `ValidationError` |
| Every placeholder DB password | Parametrized over `_DEFAULT_DB_PASSWORDS` | Each value raises `ValidationError` |
| 15-character DB password | `...:correct-horse-1@...` | `ValidationError` |
| 16-character DB password | `...:correct-horse-12@...` | Accepted (no connection) |
| SQLite in production/staging | `database_url="sqlite:///..."` | `ValidationError` |
| Staging with an empty key / SQLite | `Settings(app_env="staging", secret_key="", ...)` | `ValidationError`; no ephemeral key |
| Staging with production-like values | 40-character key + `PROD_DB` | Accepted |
| `ACCESS_TOKEN_EXPIRE_MINUTES=0` | `Settings(..., access_token_expire_minutes=0)` | `ValidationError` |
| Wildcard CORS in production/staging | `CORS_ORIGINS="*"` | `ValidationError` |
| Allowed CORS origin | `GET /api/models` with `Origin: http://localhost:3000` | `access-control-allow-origin: http://localhost:3000` |
| Denied CORS origin | `GET /api/models` with `Origin: http://evil.example` | No `access-control-allow-origin` |
| `.env` not tracked | `git check-ignore .env` | Ignored |
| `.env.example` only placeholders | Repository review | No real credentials |
| `API_BASE_URL` not baked into client JS | Build with a test URL, run with another, grep `.next/static/chunks` | Internal test URL absent |
| Non-root container | `podman run --rm --entrypoint id formnexa-api:audit` | `uid=1000(appuser)` |
| Missing/invalid migration target | Container run with an unreachable database | Fails fast, no serving |

The repeatable checks are in `apps/api/tests/test_security.py` and the GitHub
Actions workflow. The final command/output record is in [`REPORT.md`](../REPORT.md).

## Docker / deployment

`infrastructure/docker/Dockerfile.api`:

- Single-stage build; runtime dependencies only (no build stage; `psycopg[binary]` wheels and Python 3.11-slim base).
- `appuser` (`uid=1000`), no root.
- `ENTRYPOINT ["/usr/local/bin/formnexa-entrypoint"]`; with `RUN_MIGRATIONS=true` the
  entrypoint runs `alembic upgrade head` and then `exec "$@"`.
- Healthcheck on `/healthz`.
- `docker-compose.yml` uses PostgreSQL 17-alpine, a healthcheck,
  `depends_on: service_healthy`, `RUN_MIGRATIONS=true`, and publishes
  `127.0.0.1:8000:8000`.

`POSTGRES_PASSWORD` and `SECRET_KEY` are required by compose (`:?`),
because an empty value would silently create an insecure configuration.

## Residual risks / before public exposure

- **No authentication or authorization.** The API is currently a public read
  catalogue. Do not expose write endpoints or file uploads without adding
  authentication, authorization and rate limiting.
- **No rate limiting or request-size limits.** Add a reverse-proxy/WAF or
  application middleware before public internet exposure.
- **No upload/file serving.** Model files are seeded as metadata only; the
  API does not serve user uploads. `thumbnail`/`preview_file` are public
  metadata references, not a file-serving route.
- **Migrations on every replica.** The current entrypoint runs
  `alembic upgrade head` on each API replica. For scaling, run migrations
  as a separate one-shot job with a lock, or use a migration service.
- **`count` is the page size.** `/api/models` returns up to
  `limit` (default 100) rows; `count` is the number in the response, not a
  total. Add pagination/total when the catalogue exceeds 100 rows.
- **Secrets in the environment.** The container injects configuration via
  environment variables. For production, use a secret manager or a
  container orchestrator secret store; do not commit `.env`.
- **CI values are dummies.** `.github/workflows/ci.yml` uses only
  placeholder passwords/keys and `permissions: contents: read`. It does
  not use repository secrets.

## Baseline

The baseline is verified with SQLite (backend tests), PostgreSQL via
`pgserver` (migration test), a PostgreSQL 17 container, and the API image
built/running under Podman. The exact pass/skip counts, the final GitHub
Actions run and commit hash are recorded in [`REPORT.md`](../REPORT.md);
this page intentionally does not duplicate a run that can go stale.