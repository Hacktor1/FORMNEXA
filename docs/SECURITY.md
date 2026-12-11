# Security — FORMNEXA (PHASE 1.5.2 — Accounts, Creator Identity, Project Ownership & Project Assets)

Scope: the FastAPI API, the Next.js web app, the Docker image and the
configuration. This page describes the **verified baseline**, including the
PHASE 1.4 account/authentication surface and the PHASE 1.5.1 creator/project
ownership layer. It is not a complete security certification. The audit report is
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
4. **Least privilege in the container.** The API runs as a non-root user (`appuser`)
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
| `APP_PUBLIC_URL` | Recommended | Absolute `http`/`https` origin with no path/query/fragment; used to build e-mail links. |
| `SESSION_IDLE_MINUTES` | Optional | Positive integer; sliding session idle limit. Default `60`. |
| `SESSION_ABSOLUTE_HOURS` | Optional | Positive integer; maximum session lifetime regardless of activity. Default `720` (30 days). |
| `EMAIL_MODE` | Optional | `none`, `console_file` or `smtp`; default `none`. `none` makes registration/password reset fail with `503` rather than claim delivery. |
| `EMAIL_OUTBOX_PATH` | Optional | JSONL outbox path used by `console_file`; file is created mode `0600`. |
| `EMAIL_FROM` | Optional | Sender address. |
| `EMAIL_VERIFICATION_TTL_HOURS` | Optional | Positive integer; default `24`. |
| `PASSWORD_RESET_TTL_MINUTES` | Optional | Positive integer; default `60`. |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USERNAME` / `SMTP_PASSWORD` / `SMTP_STARTTLS` / `SMTP_SSL` | Optional | Used only with `EMAIL_MODE=smtp`. `SMTP_HOST` must be a hostname, not a URL. SMTP credentials are secrets; keep them out of the repository and out of logs. |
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

## Authentication surface

The PHASE 1.4 implementation is in `app/api/auth.py` and `app/services/auth.py`;
the schema is migrations `0002_auth` and `0003_sessions` (`users`, `sessions`, `auth_tokens`,
`auth_audit_events`). It is authentication, not authorization: there are no roles,
collaborators or team permissions. PHASE 1.5.1 adds owner-only access to a user's own
creator profile and projects; see **Authorization and content ownership** below.

- **Registration** returns the same generic message whether the address is new
  or already exists. A verification token is created only for a new account.
  If no e-mail sender is configured, the whole registration is rolled back and
  the API returns `503`; it never reports a success it cannot deliver.
- **Login** returns the same `401 Invalid email or password.` for an unknown
  account, a wrong password and an unverified account. Unknown accounts still
  perform a dummy Argon2id verification. An unverified account never receives
  a session. Sessions are independent: each login creates its own opaque
  session, so two devices can remain signed in; logging in does not rotate
  unrelated sessions away.
- **Cookies** are opaque 256-bit tokens. Only the SHA-256 hash is stored; the
  raw token appears only in the `Set-Cookie` value. The cookie is `HttpOnly`,
  `SameSite=Lax`, `Path=/`, and `Secure` in staging/production (the production
  name is `__Host-formnexa_session`, which also requires `Secure`, `Path=/`
  and no `Domain`). Sessions expire after `SESSION_IDLE_MINUTES` of inactivity
  and at most `SESSION_ABSOLUTE_HOURS`; `last_seen_at` is updated on use.
- **CSRF** is a header (`X-CSRF-Token`) checked against the session's
  server-side CSRF value on all cookie-authenticated mutations: logout,
  password change. Password reset and e-mail verification are single-use
  token links and do not rely on the session cookie. A missing or wrong CSRF
  value returns `403`.
- **Tokens** are 256-bit URL-safe values. `auth_tokens` stores only the hash;
  a token can be used once for its purpose, is checked for expiry, and
  consumption is committed with the action. Reset also revokes all sessions
  and records the audit event. E-mail verification consumes the token and
  stamps `users.email_verified_at`. Resending a verification link consumes
  older unexpired verification links for that account and returns the same
  generic response for unknown and already-verified addresses.
- **Password change** requires the current password, rejects a password equal
  to the current one, revokes all sessions for the account and issues a new
  session for the current device. **Password reset** requires a valid
  unexpired reset token, changes the password, consumes the token, revokes all
  existing sessions and leaves the user to sign in with the new password.
- **Rate limiting** is in-process and IP/e-mail keyed: registration
  10 IP/h and 5 e-mail/h; login 20 IP/15 min and 10 e-mail/15 min; password
  change 10 IP/15 min; forgot-password 20 IP/h and 5 e-mail/h; reset 20 IP/15
  min; verification 30 IP/15 min; verification resend 20 IP/h and 5 e-mail/15
  min. Exceeding a limit returns `429` with `Retry-After`. This is not shared
  across workers/replicas; use Redis or an edge limiter before multi-instance
  deployment.
- **Audit** rows are inserted for registration rejection/success, login success
  and both failure reasons, password-change success/failure, password-reset
  request/completion and e-mail verification. They store event type, user
  (nullable), IP, user agent and a JSON details object; no password, password
  hash or raw token is written.
- **Database**: passphrases are Argon2id (OWASP starting parameters), never
  reversible in the database. Passwords are never serialized in API responses
  and are not logged. Raw session/token hashes are not valid credentials.

## Authorization and content ownership

PHASE 1.5.1 adds a narrow ownership layer; it is not a role/permission system.

- **Identity comes only from the validated session.** The API never accepts an owner or creator id from the body/query/path as proof. `POST /api/projects` creates a draft for the session user; `PATCH/DELETE /api/projects/me/{slug}` and `/publish`/`/unpublish` scope the query by `owner_user_id = session.user`. A foreign or nonexistent project returns `404`; a missing/invalid session returns `401`.
- **One scoped fetch per resource.** `get_owned_project` selects by slug **and** owner in the same query; there is no fetch-then-compare-in-Python. `get_public_project` selects a published project and applies the public visibility predicate; the public list and public detail share that predicate rather than the list filter protecting only the collection.
- **Status and visibility are separate and explicit.** New projects are `draft`/`private`; the create schema rejects `visibility` and `status` (`extra_forbidden` → 422). Publish/unpublish are explicit endpoints. Public listing requires `status='published' AND visibility IN ('public','unlisted')`. Private/draft projects are absent from listing and return 404 on public detail. Published `unlisted` projects are hidden from listing/search but reachable by direct URL, per this documented policy; published `public` appears in both.
- **CSRF on every cookie-authenticated mutation.** Creator create/update and all project create/update/publish/unpublish/delete require `X-CSRF-Token`; missing/wrong values return 403 without resource details. Login/registration/verification/reset remain token/one-time flows.
- **Public responses are allowlisted.** `CreatorPublic`, `ProjectSummary` and `ProjectDetail` contain no email, password hash, user id, session id, CSRF token, storage path or checksum. A test asserts the exact public key set, not just the absence of one field.
- **Frontend guards are UX only.** `/workspace` and `/creator/edit` redirect anonymous users, and private pages use dynamic/no-store rendering; the backend still enforces every check. Client mutations call the same-origin `/api/[...path]` proxy with CSRF.
- **Tests cover the attack matrix:** unauthenticated 401; foreign account PATCH/DELETE 404; foreign account `/projects/me` empty; private draft absent from public list and 404 on public detail; unlisted absent from listing but 200 direct; publish/unpublish transitions; duplicate slug/creator 409; forged owner/status/visibility 422; public DTO key isolation. The suite is green locally and in CI.

### Project assets: ownership, visibility and delivery

PHASE 1.5.2 adds a metadata-only `project_assets` table and a filesystem storage layer. The security model is the same owner-scoped pattern, extended to files:

- **Owner-only mutations.** Upload, metadata PATCH and DELETE are served only by `/projects/me/{slug}/assets*` and are scoped by `projects.owner_user_id = session.user.id` in the same query. A foreign or nonexistent project returns **404**, not 403, so existence is not leaked. There is no owner/project/asset id accepted from the body.
- **CSRF on every asset mutation.** `POST`, `PATCH` and `DELETE` require `X-CSRF-Token`; missing or wrong tokens return 403 without resource details. Uploads are multipart form data, but the CSRF header is still mandatory.
- **Public delivery re-checks the project on every request.** `GET /api/projects/{slug}/assets` and `GET /api/assets/{id}/download|preview` are not cached by authorization: each request loads the project and requires `status='published' AND visibility IN ('public','unlisted')`. A private, draft, unpublished or unlisted-project-after-unpublish asset returns 404. Publish alone does not make assets public; `visibility='public'` is required for discovery, while `unlisted` is direct-URL-only.
- **No paths or storage keys in public responses.** Public/owner DTOs expose only `id`, `filename`, `display_name`, `description`, `asset_type`, `format`, `mime_type`, `size_bytes`, `sha256`, `sort_order`, timestamps and signed-looking relative URLs (`download_url`, `preview_url`). `storage_key` and filesystem paths never appear. A test asserts the public key set.
- **Content is validated, not headers.** Extension allowlist (`.stl`, `.3mf`, `.glb`, `.jpg`, `.jpeg`, `.png`, `.webp`) plus magic-byte sniffing; declared `Content-Type` is not trusted. 3MF is inspected as a ZIP (PK signature, content-types, no traversal, contains a `.model`) without extraction. GLB JSON chunk is decoded with padding tolerance; STL is ASCII or binary with a triangle-count sanity check. SVG, executables, archives other than 3MF and mismatched extensions/content are rejected with 422.
- **Safe download behavior.** Files are served by the API, not a static directory, with `Content-Disposition: attachment` (download) or inline preview for images/GLB, `X-Content-Type-Options: nosniff`, and no user-controlled path. Private assets are never reachable through a public static route.
- **Quotas and cleanup.** Per-file (50 MiB) and per-account (1 GiB) limits are enforced before writing. A failed validation or quota rejection leaves no row and no blob. Deleting an asset or project removes the blob after the DB transaction commits (best-effort; an orphan is never served).
- **Tests cover** the full attack matrix: unauthenticated/wrong CSRF 403, foreign account 404, draft/private/unpublished 404, unlisted direct-only, MIME/extension spoofing, SVG/exe/.gz rejection, path traversal and 3MF entry traversal, oversized/empty files, quota overflow, checksum correctness, metadata-only storage (no bytes in PostgreSQL), and storage cleanup after asset/project delete.

## Deployment and e-mail configuration

Deployment is intentionally boring: one API image, one PostgreSQL 17
database, and secrets supplied by the environment/secret store. The Docker
image installs `requirements.lock.txt`, runs `alembic upgrade head` when
`RUN_MIGRATIONS=true`, then starts uvicorn. The compose file publishes the API
on `127.0.0.1:8000` and starts PostgreSQL with a health check.

Required / meaningful variables:

- `APP_ENV=production` (or `staging`), `SECRET_KEY` (>=32 characters, unique),
  `DATABASE_URL` (PostgreSQL only in hardened environments) or the compose
  `POSTGRES_*` values, and `CORS_ORIGINS` (explicit front-end origins).
- `APP_PUBLIC_URL` must be the public HTTPS origin used in e-mail links
  (for example `https://formnexa.example`). Verification and reset links are
  built as `{APP_PUBLIC_URL}/verify-email?token=...` and
  `{APP_PUBLIC_URL}/reset-password?token=...`; do not point them at the internal
  API or at an address that cannot be reached by the recipient.
- `EMAIL_MODE`: use `smtp` in production. `none` is a development/test
  convenience; it is a hard failure for account actions (registration,
  verification resend and password reset return `503`) and is logged, never a
  silent fake success. `console_file` is a local outbox only and must not be
  used in production because it writes live links to disk.
- SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`,
  `SMTP_STARTTLS` and `SMTP_SSL`. Use exactly one transport: port 465 with
  `SMTP_SSL=true` and `SMTP_STARTTLS=false`, or port 587 with
  `SMTP_STARTTLS=true` and `SMTP_SSL=false`. Both TLS flags enabled is a
  startup/validation error. TLS uses the system CA store; a certificate or
  hostname failure is a delivery error, not a silent fallback to plaintext.
  Credentials belong in a secret manager, not in `.env`, Git or logs. There
  must be no committed SMTP password; `.env.example` leaves every value blank.

Local smoke path:

```bash
cp .env.example .env          # replace SECRET_KEY, POSTGRES_PASSWORD and any
                             # APP_PUBLIC_URL / SMTP values before real use
docker compose -f infrastructure/docker/docker-compose.yml up --build
curl -fsS http://127.0.0.1:8000/healthz
```

The entrypoint applies migrations before the API starts. If the database is not
reachable the container should fail/restart rather than serve against an old
schema. Verify delivery with a real SMTP provider in staging; the repository
contains no working credentials and this project has not claimed a production
mail-delivery test.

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
| Session/token TTL `0` | `Settings(..., session_idle_minutes=0)` | `ValidationError` |
| `EMAIL_MODE=invalid` | `Settings(..., email_mode="carrier-pigeon")` | `ValidationError` |
| `SMTP_HOST=https://mail.example` | `Settings(..., email_mode="smtp", smtp_host="https://mail.example")` | `ValidationError` |
| Auth registration/reset without e-mail sender | `POST /api/auth/register` / `/api/auth/password/forgot` | `503`; no user/token left behind |
| Duplicate registration | Same e-mail twice | Same generic `202`; one account, one verification token |
| Login unknown vs wrong password | Two requests | Same `401` body and detail |
| Login unverified | Register without verifying | `403` verification-required, no `Set-Cookie`; after verification, `200` |
| Independent sessions / revocation | Two clients and password change | Both valid before; password change revokes the other device, keeps the current device valid with a new session; logout revokes only the current session |
| Logout/password change without CSRF | Header omitted | `403` |
| Token replay / expired token | Reuse or backdate `expires_at` | `400` |
| Reset completion | Password reset | All existing sessions revoked |
| Secure/HttpOnly/SameSite cookie | Production login | `__Host-formnexa_session`, `Secure`, `HttpOnly`, `SameSite=Lax` |
| Exceeded auth limit | Forced limiter failure | `429` with `Retry-After` |
| Wildcard CORS in production/staging | `CORS_ORIGINS="*"` | `ValidationError` |
| Allowed CORS origin | `GET /api/models` with `Origin: http://localhost:3000` | `access-control-allow-origin: http://localhost:3000` |
| Denied CORS origin | `GET /api/models` with `Origin: http://evil.example` | No `access-control-allow-origin` |
| `.env` not tracked | `git check-ignore .env` | Ignored |
| `.env.example` only placeholders | Repository review | No real credentials |
| `API_BASE_URL` not baked into client JS | Build with a test URL, run with another, grep `.next/static/chunks` | Internal test URL absent |
| Creator/project ownership | Owner vs second account on PATCH/DELETE/publish/unpublish | Owner 200; second account 404 with no project data |
| Cross-account `/projects/me` | Request with owner 2 cookie | Empty list; no owner 1 project |
| Private draft isolation | Public list/detail for a draft/private project | Absent from list; public detail 404; owner route still works |
| Unlisted policy | Publish as unlisted, request public list/detail/list filter | Absent from list/search; direct public detail 200 per documented policy |
| Forged create fields | POST `/api/projects` with `visibility`/`owner_user_id` | 422 `extra_forbidden`; default draft/private |
| Public DTO isolation | Inspect creator/project public JSON | No email, password hash, user id, session id or CSRF key |
| Slug/creator uniqueness | Duplicate public slug and duplicate creator for account | 409 |
| Auth CSRF on content writes | Mutation without `X-CSRF-Token` | 403 |
| Non-root container | `podman run --rm --entrypoint id formnexa-api:local` | `uid=1000(appuser)` |
| API migrations/health/catalog | `podman run` with PostgreSQL 17, `RUN_MIGRATIONS=true`, `EMAIL_MODE=smtp` | healthy; `/healthz` 200 (`database: reachable`); `/api/models` returns 4 models; startup migrations complete |
|| Missing/invalid migration target | Container run with an unreachable database | Fails fast, no serving |
|| Asset auth/CSRF | Upload/PATCH/DELETE without session or with wrong CSRF | 403; valid owner request succeeds |
|| Cross-account asset access | Second account PATCH/DELETE/list on owner project | 404 with no asset data |
|| Private/draft/unpublished isolation | Public asset list/download for those projects | 404; published unlisted direct-only, absent from listing |
|| MIME/extension spoofing | Content-Type or extension mismatched with magic bytes | 422; SVG/exe/.gz rejected |
|| Path/3MF traversal | Filename or ZIP entry containing `..`/absolute paths | Rejected; no file written outside storage root |
|| Checksum/metadata-only storage | Inspect DB after upload | SHA-256 present; no file bytes in any column; `storage_key` never in API JSON |
|| Quotas/cleanup | Oversized file, per-account cap, delete asset/project | 422/409 as applicable; storage root empty after deletes |

The repeatable checks are in `apps/api/tests/test_security.py` and the GitHub
Actions workflow. The final command/output record is in [`REPORT.md`](../REPORT.md).

The PHASE 1.4.3 verification adds the Argon2 lockfile regressions for the
API/root metadata, `requirements.lock.txt` and both `uv.lock` files; a
separate PostgreSQL 17 CI job for the migration marker; and a production
`NullEmailSender` registration rollback test that asserts `503` with no user
or token left behind. The workflow no longer hides the PostgreSQL marker
behind the SQLite backend job.

PHASE 1.5.2 adds 16 asset regression tests (16/16) and updates the backend
suite to **162 passed, 1 skipped** of 163 collected on SQLite, with the full
suite (minus the PostgreSQL migration marker) also running against PostgreSQL
17 in CI. The frontend adds an asset-manager smoke test, bringing the suite
to **44 passed in 12 files**, with typecheck, lint and the production build
green. The PostgreSQL job runs the full suite with `TEST_DATABASE_URL` and a
separate migration-marker job; the Docker job builds the API image, starts it
against PostgreSQL 17, waits for `/healthz`, and checks `/api/models`.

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

Project asset bytes use a named volume (`formnexa_assets`) mounted at
`/app/storage/assets` and configured through `FORMNEXA_ASSET_STORAGE_ROOT`.
The directory is created and owned by `appuser` in the image, so the volume
is writable without root. Metadata remains in PostgreSQL; deleting the volume
orphans blobs that are never served, so treat it as durable storage with a
backup/retention policy rather than ephemeral cache.

## PHASE 1.8A — model ownership & lifecycle authorization

- **Server-side ownership:** the owner id comes only from the authenticated `AuthSession.user.id`. No request schema accepts `owner_user_id`/`owner_id`; create binds the session user, while read/update/delete/publish use a SQL predicate with `Model.owner_user_id == user_id`. Foreign and nonexistent slugs are indistinguishable and return 404.
- **Visibility predicates:** public list requires `status='published' AND visibility='public'`; public detail accepts `status='published' AND visibility IN ('public','unlisted')`. Draft/private and foreign models never return from public endpoints. Unlisted rows are hidden from listing but reachable by direct slug, matching the existing project policy.
- **CSRF/session:** all owner mutations require a verified session and `X-CSRF-Token`; reads require a session but not CSRF. New models are created as draft/private and require a Creator profile. `status`/`visibility` are rejected in the create body.
- **Publish fail-closed:** publish requires title/description plus a current primary supported 3D file (STL, 3MF or GLB with a storage key and non-zero size); otherwise 409. There is no fake primary file. Unpublish sets draft/private.
- **DTO isolation:** public models expose an explicit metadata/file allowlist and omit owner ids, storage paths, checksums, sessions and CSRF tokens. Owner DTOs include lifecycle/ownership fields only on the owner routes.
- **Migration integrity:** `0007` adds checks for `models.status`/`visibility`, `model_files.purpose`, and current/superseded consistency, indexes, a legacy backfill to published/public with NULL ownership, and draft/private defaults for new rows. SQLite batch rebuild and PostgreSQL downgrade/re-upgrade are covered.
- **Verification:** SQLite full suite **214 passed, 1 skipped** (215 collected); PostgreSQL 17 full suite **215 passed** plus migration marker **1 passed**; frontend **88 passed** in 20 files; lint/typecheck/build clean; Docker image build and API health/data check against PostgreSQL 17 pass. CI is recorded in [`PHASE_1.8A_REPORT.md`](PHASE_1.8A_REPORT.md) after push.
- **Residual:** unlisted direct URL is a documented policy, not protection against a leaked link; no malware scanning, signed URLs/S3, thumbnails, 3D conversion, model versioning beyond primary replacement, roles/collaborators or full Creator Studio. Legacy NULL-owned seed models remain curated public rows and cannot be modified by ordinary users.

## PHASE 1.8B — model file upload, storage & delivery authorization

- **Owner/upload authorization:** `POST /api/models/me/{slug}/files` and `DELETE /api/models/me/{slug}/files/{id}` require a verified session, a Creator profile, `X-CSRF-Token`, and a SQL predicate tying `Model.owner_user_id` to the session user. The purpose comes only from the validated query parameter (`primary`/`source`/`preview`); ownership/status are never client inputs. Foreign and nonexistent models return 404.
- **Content-derived validation:** the client `Content-Type`/filename are not trusted. Magic-byte parsers derive STL/GLB/3MF and canonical MIME; 3MF is inspected as an in-memory ZIP without extraction, rejecting traversal and enforcing total-uncompressed (200 MiB) and model-XML (16 MiB) limits. Invalid bytes/fake MIME return 400 with no storage row/blob.
- **Streaming and quota:** the upload is streamed to a random server-side key in bounded chunks; the per-file cap is enforced while reading, not only from `Content-Length`; the account quota is checked before/after under a per-user lock and model row lock. Concurrency is serialized per account, and concurrent primary replacement is serialized per model. A failed commit rolls back the database and removes the new blob; a failed file write leaves no metadata row.
- **One-current-primary and lifecycle:** a partial unique index (`uq_model_files_one_current_primary` where `purpose='primary' AND is_current`) plus application-level superseded marking make replacement atomic. Publishing requires a current supported primary (STL/3MF/GLB); deleting the last current primary demotes the model to draft/private. Public visibility is re-checked on every download/preview; draft/private and foreign files return 404.
- **DTO isolation:** owner and public file DTOs are allowlisted and omit `storage_key`, `storage_path`, checksum, internal ids (beyond the public file id) and internal metadata. Public downloads set `Content-Disposition: attachment` with a sanitized filename; previews use the GLB MIME and inline disposition for preview. Unauthorized public access is 404, not 403.
- **Migration integrity:** `0008_model_files_storage` adds `storage_key` (String 512, nullable), `uq_model_files_storage_key`, `uq_model_files_one_current_primary` (unique partial), `quota_locks` and the `model_files` sequence; it backfills the newest legacy current primary per model before adding the partial unique index and is reversible on SQLite/PostgreSQL. The full migration suite runs on both databases.
- **Verification:** SQLite full suite **214 passed, 1 skipped** (215 collected); PostgreSQL 17 full suite **215 passed**; frontend **88 passed** in 20 files; lint/typecheck/build clean; Docker build/health/data checks pass. CI run `48830634371` is green for all four jobs and is recorded in [`PHASE_1.8B_REPORT.md`](PHASE_1.8B_REPORT.md).
- **Residual:** no malware/virus scanning, thumbnails, 3D conversion, signed URLs/S3, version history beyond primary replacement, browser upload UI/E2E or production deployment/load/backup drill. Legacy `storage_path` rows are not migrated to `storage_key` and are not served by the new routes. Unlisted direct URL remains a policy, not leak protection.

## Residual risks / before public exposure

- **Authentication exists; ownership is minimal.** `users`/`sessions` and the PHASE 1.5.1 creator/project ownership layer are in place. A user may own at most one creator profile and their own projects; there are no roles, collaborators, teams or shared permissions. The public API exposes only published public/unlisted projects and public creator profiles. Keep this a single-owner catalogue until role/collaborator and moderation design is tested. Project asset uploads and PHASE 1.8B model uploads are owner-only and public delivery is visibility-gated, but there is still no malware scanning, virus definitions, per-asset purpose/scan state or signed-URL access model; add these before public exposure of untrusted files.
- **Rate limiting is per-process.** The app limiter is in memory; multiple
  workers/replicas each count separately. Add a shared limiter (Redis) or
  edge/WAF throttling before public internet exposure. Request-body size
  limits are also expected at the proxy.
- **E-mail verification is enforced at login.** A user with `email_verified_at IS NULL` cannot authenticate; login returns `403` with a verification-required message and no session, while unknown accounts and wrong passwords still return the same generic `401`. The frontend shows the verification state and offers a resend action. Still not implemented: e-mail change, account deletion/export and MFA.
- **Catalog files and scanning.** PHASE 1.8B implements owner model uploads for STL/3MF/GLB with content validation, quotas, bounded streaming and public/owner delivery; `thumbnail`/`preview_file` remain public metadata references, not file-serving routes. There is still no malware scanning, thumbnails, 3D conversion or virus scanning.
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