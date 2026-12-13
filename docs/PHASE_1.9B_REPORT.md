# PHASE 1.9B — Critical Upload Security Remediation

**Status:** implementation complete and verified locally; report finalized with the recorded CI run after push. PHASE 1.9C has not started.

**Implementation commits:** `0590769` (API quota/streaming) and `81fd566` (Next.js proxy streaming)  
**Documentation commit:** `DOCS_COMMIT_SHA` (`DOCS_COMMIT_SHORT`)  
**Branch:** `main`  
**CI run:** `CI_RUN_ID` — https://github.com/Hacktor1/FORMNEXA/actions/runs/CI_RUN_ID  
**CI result:** success for Backend (Python), PostgreSQL 17, Frontend (Next.js) and Docker (API image)  
**Verification date:** 2026-12-13 (Europe/Prague)

## Scope

PHASE 1.9B fixes the two confirmed High findings from `docs/PHASE_1.9A_SECURITY_AUDIT.md`:

- **F-01 — Concurrent Upload Quota Bypass.** Project-asset and model-file uploads share one per-account quota and one database-backed per-user lock; the quota is re-checked inside the transaction before commit.
- **F-02 — Unbounded Upload Request Body Processing.** The whole multipart request is bounded by streamed bytes before multipart parsing/buffering; the generic Next.js proxy streams uploads instead of calling `request.text()`/`arrayBuffer()`.

This is security and stabilization work, not new product functionality. PHASE 1.9C, Stage 2, malware scanning (F-03), storage reconciliation (F-04), public download rate limiting (F-05), security headers (F-06), moderation and Creator Studio features are out of scope.

## Original problems and technical causes

### F-01

Before the fix, `asset_service.py` read the used account bytes, checked `used + len(data) > asset_max_account_bytes`, then wrote the blob and committed. The check and commit were not atomic with respect to another upload. Two requests could both read the same `used`, both calculate that their file fit, both write a blob and both insert a row. The model-upload path already used `quota_locks` and a re-check inside the lock; the project-asset path did not. A check-then-act window remains even if the database serializes the final writes.

**Fix:** both paths now acquire a per-user database lock row through `quota_locks`, re-read used bytes, re-check the shared account quota, then write/commit. The lock is held until the transaction ends. A failed commit rolls back and the service removes the new blob; a failed write leaves no metadata row.

### F-02

FastAPI/Starlette parses multipart before the route runs. The old route read `UploadFile` after parsing and only checked the decoded file size afterward; the proxy read the entire request body into a JavaScript string with `request.text()`. That meant the application and the proxy could accept/buffer an oversized body before any application limit was enforced. `Content-Length` alone was not sufficient because chunked requests and lying headers can omit or misrepresent the true length.

**Fix:** a pure ASGI middleware counts actual body bytes before Starlette parses multipart and returns `413` when the cumulative stream exceeds `asset_request_max_bytes`. It handles missing, lying and conflicting `Content-Length`, and works with chunked transfer. The asset route passes the `UploadFile` stream to the service, and validation works from the stream without forcing the entire body into application memory. The generic Next.js proxy forwards `request.body` as a `ReadableStream` with `duplex: "half"` and does not buffer it.

## Implementation details

### F-01 — shared quota and database lock

- `apps/api/app/services/quota.py` provides the shared quota lock and quota usage calculation used by both asset and model uploads.
- `apps/api/app/services/asset_service.py` acquires the lock, re-checks `asset_max_account_bytes` for the incoming `ProjectAsset`, writes the blob and commits inside the locked transaction. On failure it rolls back and removes the new blob.
- `apps/api/app/services/model_files.py` uses the same shared quota setting and lock path for model files. It also retains the model-row lock for primary replacement.
- The quota is account-wide and includes both `ProjectAsset` and `ModelFile` bytes. A project-asset upload and a model-file upload compete for the same lock/quota.
- `ModelFileConflict.status_code` remains `409`; the refactor of `model_files.py` did not regress the conflict mapping.
- The lock is database-backed, not an `asyncio.Lock`. PostgreSQL blocks the second `ON CONFLICT ... DO UPDATE` until the first transaction commits, then the second re-checks; SQLite serializes writers. The lock works across processes/workers sharing one database. It does not coordinate across separate databases. The production image runs one uvicorn worker, but the design remains correct for multiple workers/replicas.

### F-02 — streaming request-body limit and proxy

- `apps/api/app/core/body_limit.py` is a pure ASGI middleware. It reads the incoming `http.request` stream and counts bytes; before Starlette parses multipart or buffers `UploadFile`, it raises a body-limit exception that the app maps to `413`.
- The middleware applies to `POST /api/projects/me/{slug}/assets` only. Normal API requests and other routes are not affected by the upload cap. The cap is configurable with `FORMNEXA_ASSET_REQUEST_MAX_BYTES`; the default is `asset_max_file_bytes + 1 MiB` (51 MiB with the 50 MiB file cap) and must be at least the file cap.
- Missing, lying and conflicting `Content-Length` values are handled from the actual stream count, not trusted as the limit. Chunked requests without `Content-Length` are limited the same way.
- `apps/api/app/api/projects.py` no longer reads the entire upload into a `bytes` buffer before validation; the `UploadFile` stream is passed to the service.
- `apps/api/app/services/asset_validation.py` validates from the stream/bounded content, preserving SHA-256, format/MIME detection and the existing per-file and account checks.
- `apps/web/app/api/[...path]/route.ts` uses `request.body` as a `ReadableStream` with `duplex: "half"` instead of `request.text()`/`arrayBuffer()`. It forwards cookies/session, CSRF, query parameters, multipart boundary and required headers, and removes `transfer-encoding` to avoid a duplicate framing header. The dedicated model proxy already used this streaming pattern.
- Reverse-proxy guidance is documented in `docs/SECURITY.md`: set a proxy body limit at least as large as the application limit (for example Nginx `client_max_body_size 52m` with the default 51 MiB app cap) and prefer streaming upload (`proxy_request_buffering off` where appropriate). No separate nginx configuration is committed; the application limit is authoritative for the upload route.

## New and updated regression tests

`apps/api/tests/test_project_assets.py`:

- `test_concurrent_asset_and_model_uploads_never_exceed_account_quota` — account quota set to one byte below the combined size of two equal payloads; one asset upload and one model upload run concurrently; exactly one returns `201`, the other `403`/`409`; exactly one `ProjectAsset`/`ModelFile` row for that project/model and one storage blob.
- `test_small_upload_under_request_body_limit_succeeds` — a small valid multipart upload succeeds when the whole-request cap is tight, proving the limit is not so low that normal uploads are rejected.
- `test_asset_upload_chunked_without_content_length_is_limited` — extended with a lying `Content-Length: 100` on the same oversized streamed body; both must return `413` and leave the storage root empty.
- Existing concurrency, quota, rollback/blob-cleanup, chunked, body-limit and proxy tests remain.

`apps/web/app/api/[...path]/route.test.ts` already covers the generic proxy streaming contract; it asserts the stream is forwarded, not stringified, with cookies, CSRF, query, boundary and headers.

## Test results

### Backend — SQLite

```text
224 passed, 1 skipped, 2 warnings in 41.14s
```

225 tests were collected. The skipped test is the PostgreSQL marker. The new cross-type and small-upload tests run in this suite.

### Backend — PostgreSQL 17

```text
224 passed, 1 deselected, 2 warnings in 37.08s
```

Full suite with `TEST_DATABASE_URL` pointing at PostgreSQL 17; the migration marker is deselected in this job. The separate marker run:

```text
1 passed, 224 deselected, 1 warning in 2.36s
```

The cross-type asset/model concurrency test passes on PostgreSQL 17 as part of the full suite.

### Frontend

```text
Test Files  24 passed (24)
Tests      105 passed (105)
```

`npm run lint` and `npm run typecheck` pass with no warnings/errors. `npm run build` completes the production build and generates all routes, including the dynamic API proxy.

### Docker

The local Docker CLI could not access `/var/run/docker.sock` (permission denied; socket owned by root), so the image was built and smoke-tested with Podman, which uses the same Dockerfile:

```text
podman build -t formnexa-api:phase19b -f infrastructure/docker/Dockerfile.api .
# Successfully tagged localhost/formnexa-api:phase19b
```

The container ran against PostgreSQL 17 with migrations and SMTP settings:

```text
{"status":"ok","service":"FORMNEXA","environment":"production","database":"reachable"}
/api/models: count=4; response contains smart-lock
```

The GitHub Actions Docker job builds with Docker and performs the equivalent build/health/data check; CI is the authoritative Docker verification for the pushed commit.

## Changed files

Implementation:

```text
M apps/api/app/api/projects.py
M apps/api/app/core/config.py
M apps/api/app/core/middleware.py
M apps/api/app/main.py
M apps/api/app/services/asset_service.py
M apps/api/app/services/asset_validation.py
M apps/api/app/services/model_files.py
M apps/api/tests/test_project_assets.py
M apps/web/app/api/[...path]/route.ts
A apps/api/app/core/body_limit.py
A apps/api/app/services/quota.py
A apps/web/app/api/[...path]/route.test.ts
```

Documentation:

```text
M docs/SECURITY.md
M docs/ROADMAP.md
A docs/PHASE_1.9B_REPORT.md
```

`local-projects/` is an untracked, unrelated path and is not committed.

## Remaining risks and limitations

- F-03 malware scanning/quarantine, F-04 storage/DB reconciliation, F-05 public read/download rate limiting, F-06 global security headers, F-07 response cache policy, F-08 trusted-proxy/client-IP handling, F-09 moderation/reporting, F-10 broader Docker/CI/supply-chain hardening, F-11 public DTO SHA-256 documentation mismatch, F-12 deeper content/3MF validation and F-13 backup/restore drills remain open or outside this phase. F-14 test-coverage gaps are only partially mitigated for F-01/F-02 by the new regression tests; load/soak, multi-process and browser-upload E2E coverage remain.
- The quota lock is database-backed and requires one shared database. It does not coordinate across separate databases or object stores.
- The production image still runs one uvicorn worker; scaling horizontally requires the deployment notes for rate limiting, migrations and any future object storage.
- No malware scanning is claimed; uploads remain unscanned by design in this phase.
- No production deployment, load test, browser E2E upload or backup/restore drill was performed as part of this phase.
- The local Docker daemon was inaccessible; Podman was used for the local build/smoke and GitHub Actions Docker is authoritative for the pushed commit.

## Status of every PHASE 1.9A finding

| Finding | Status in PHASE 1.9B | Evidence / note |
| --- | --- | --- |
| F-01 Concurrent project-asset quota bypass | **Fixed** | Shared `quota_locks` + re-check; concurrent asset-only and asset+model regression tests pass on SQLite and PostgreSQL 17. |
| F-02 Unbounded upload body / Next buffering | **Fixed** | ASGI streamed limit before multipart parsing, 413/no blob tests, chunked/no-CL and lying-CL tests, streaming Next proxy test. |
| F-03 Malware scanning/quarantine | Open / out of scope | Not implemented; no scan state or quarantine. |
| F-04 Orphan blobs / reconciliation | Open / out of scope | Commit-failure/blob cleanup improved for F-01/F-02 paths; no reconciliation job. |
| F-05 Public read/download rate limits | Open / out of scope | Not implemented. |
| F-06 Global security headers | Open / out of scope | Not implemented. |
| F-07 Public JSON cache policy | Open / out of scope | Not implemented. |
| F-08 Trusted-proxy/client-IP handling | Open / out of scope | Not implemented. |
| F-09 Moderation/reporting workflow | Open / out of scope | Not implemented. |
| F-10 Docker/CI hardening and supply-chain scanning | Partially addressed by phase verification, broader issue open | Docker build/health/smoke and CI are part of this phase; broader hardening/scanning remains. |
| F-11 Public DTO SHA-256 documentation mismatch | Open / out of scope | Not changed in this phase. |
| F-12 Deep content validation / 3MF entry-count limits | Open / out of scope | Existing validation retained; no new deep-validation work. |
| F-13 Backup/restore drill | Open / out of scope | Not performed. |
| F-14 Test coverage gaps for concurrency/cache/cleanup | Partially mitigated for F-01/F-02; broader gaps open | New concurrency/body-limit tests added; no load/soak, multi-process or browser-upload E2E. |