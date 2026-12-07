# Security — FORMNEXA PHASE 0 baseline

Scope: the FastAPI API, the Next.js web app, the Docker image and the
configuration. This page describes the **verified baseline**; it is not a
complete security certification. The audit report is
[`docs/AUDIT_FIX_REPORT.md`](AUDIT_FIX_REPORT.md).

## Principles

1. **Fail closed in production.** Missing or obviously unsafe secrets are a
   startup error, not a runtime surprise.
2. **Explicit allow-lists.** CORS is configured from `CORS_ORIGINS`; a
   wildcard is rejected in production.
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
| `APP_ENV` | Yes | `development`, `test` or `production`. |
| `SECRET_KEY` | Yes in production | At least 32 characters; not one of the `.env.example` placeholders (`change-me-in-production`, `changeme`, `secret`, `changeme-123`, `change...only`, `change...ring`). In development it is generated with `secrets.token_urlsafe(48)` when absent. |
| `DATABASE_URL` | Yes | Unique password; the production guard rejects common defaults and the `.env.example` placeholders (`change...only`, `change...ring`). |
| `CORS_ORIGINS` | Recommended | Comma-separated explicit origins. In production it must not contain `*`. |
| `RUN_MIGRATIONS` | Docker/entrypoint | `true` runs `alembic upgrade head` before the server. |

`.env.example` is a template. It contains no working credentials. The
repository ignores `.env` and all `.env.*` files except `.env.example`
(see `.gitignore`).

## Production guards

`apps/api/app/core/config.py` validates settings when `APP_ENV=production`:

- `SECRET_KEY` must be at least 32 characters and must not be one of the
  documented placeholders (`change-me-in-production`, `changeme`,
  `secret`, `changeme-123`, `change...only`, `change...ring`).
- The database URL must not contain a common default password or either
  `.env.example` placeholder (`change...only`, `change...ring`).
- `CORS_ORIGINS` must not contain `*`.

`RequestIDMiddleware` and the CORS middleware are configured from the same
allow-list; there is no separate permissive middleware path.

## Verification performed

| Check | Command / method | Result |
| --- | --- | --- |
| Missing `SECRET_KEY` in production | Container run with `-e APP_ENV=production` and no `SECRET_KEY` | Exit 1, clear error |
| Short `SECRET_KEY` | Container run with a 12-character key | Exit 1 |
| Placeholder `SECRET_KEY` | Container run with `change-me-in-production` | Exit 1 |
| Default/placeholder DB password | Container run with `...:***@...` | Exit 1 |
| `.env.example` placeholders | Production config test reading the template | `change...only` and `change...ring` rejected; valid unique values accepted |
| Wildcard CORS in production | Container run with `CORS_ORIGINS=*` | Exit 1 |
| Allowed CORS origin | `GET /api/models` with `Origin: http://localhost:3000` | `access-control-allow-origin: http://localhost:3000` |
| Denied CORS origin | `GET /api/models` with `Origin: http://evil.example` | No `access-control-allow-origin` |
| `.env` not tracked | `git check-ignore .env` | Ignored |
| `.env.example` only placeholders | Repository review | No real secrets |
| Non-root container | `podman run --rm --entrypoint id formnexa-api:audit` | `uid=1000(appuser)` |
| Missing/invalid migration target | Container run with an unreachable database | Fails fast, no serving |

The exact container commands are in the shell history and the test
artifacts from the audit run; the repeatable checks are in the test suite
and CI.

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
  API does not serve user uploads in PHASE 0.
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

The baseline was verified with SQLite (29 passed + 1 skipped), PostgreSQL
via `pgserver` (1 PostgreSQL migration test passed), a PostgreSQL 17
container, and the API image built/running under Podman. GitHub Actions final run 47881621814 (commit `5ed4288`) passed; the earlier CI-fix run 47867928706 (`ef178f2`) also passed. The workflow is syntactically valid and uses no production secrets.