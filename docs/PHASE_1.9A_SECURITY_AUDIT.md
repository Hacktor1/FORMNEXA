# FORMNEXA — PHASE 1.9A Security & Abuse-Resistance Audit

- **Scope:** Existing public-service surface as implemented at `718544d` on `main`: registration/login, sessions, password reset, email verification, projects, creator profiles, project assets, and owner model uploads.
- **Method:** Static inspection of the actual FastAPI/Next.js code, migrations, Docker configuration, CI workflow and tests. Relevant tests were run locally. This is not a live penetration test, and no staging/production deployment was attacked.
- **Result:** No Critical findings. Two High-severity confirmed implementation/resource-exhaustion defects, one High missing malware-quarantine protection, and several Medium missing protections. Items that block a public launch are marked below.
- **Working tree note:** `local-projects/` is an untracked, unrelated path and was not included in this report or commit.

## Executive summary

The authentication and ownership model is substantially complete: Argon2id passwords, hashed session/token records, idle and absolute session expiry, revocation, one-time tokens, CSRF on cookie-authenticated mutations, owner-scoped queries, and public DTOs with allowlisted fields. The main gaps are around concurrent quota enforcement, upload buffering and pre-processing limits, malware quarantine, orphan reconciliation, public-read abuse limits, and deployment hardening.

The most important immediate work is:

1. Fix the project-asset quota race and add a concurrency regression test.
2. Enforce request/multipart limits before multipart parsing or buffering, and stop buffering uploads through the generic Next.js proxy.
3. Add an upload quarantine/scanning path before public distribution.
4. Add storage/DB reconciliation for orphan blobs.
5. Add public read/download abuse limits and security headers, then run a restore drill before public exposure.

---

## 1. Confirmed vulnerabilities and confirmed implementation defects

### F-01 — Concurrent project-asset uploads bypass the account quota

**Severity:** High  
**Classification:** Confirmed implementation defect / concurrency race  
**Blocks public launch:** Yes

**Location**
- `apps/api/app/services/asset_service.py:193-197` — reads used storage, checks `used + len(data) > asset_max_account_bytes`, then writes.
- `apps/api/app/services/asset_service.py:199-207` — writes the blob.
- `apps/api/app/services/asset_service.py:223-229` — inserts the row and commits.
- Contrast: `apps/api/app/services/model_files.py:96-101` acquires a per-user quota lock and `:171-176` re-checks quota while holding it.
- Contrast test: `apps/api/tests/test_model_files.py:1124-1157` proves the model path prevents concurrent quota exceedance.

**Technical explanation / reproduction**
There is no per-user lock, reservation, or serializable transaction around the quota check and the final commit. Two requests can both call `_quota_used_bytes()` while neither has committed, both calculate that their file fits, both write a blob, and both insert a row. The account quota is therefore exceeded. The SQLite/PostgreSQL engine may serialize writes later, but it cannot fix the earlier check-then-act window. There is no application-level reservation row or lock on `project_assets`/the owner.

A realistic reproduction: an account near the 1 GiB account limit starts two uploads whose sizes are individually below the remaining quota but whose combined size exceeds it. Both return `201`; the sum of `ProjectAsset.size_bytes` for the owner exceeds `asset_max_account_bytes`. The model-upload path already uses `_acquire_quota_lock()` and a test demonstrates the intended behavior; the project-asset path does not.

**Realistic impact**
Storage and quota limits are not a security boundary by themselves, but bypassing them allows disk/database exhaustion, costs, and denial of service. It also breaks any billing or storage-quota guarantee presented to users. Repeated uploads can consume the account’s entire quota plus overlap.

**Recommended remediation**
Use the same narrow pattern as `model_files.py`: a per-user quota lock (or a database-level advisory/row lock) acquired before the quota check, re-check inside the lock, write/commit, and release only after commit. Alternatively reserve quota in a separate row/table with a unique constraint or serializable transaction. Add a project-asset concurrency test equivalent to `test_concurrent_uploads_never_exceed_account_quota`; do not weaken quota checks to make tests pass.

---

### F-02 — Project-asset uploads are processed after multipart parsing and can be buffered through Next.js

**Severity:** High  
**Classification:** Confirmed missing request-size protection / resource exhaustion  
**Blocks public launch:** Yes

**Location**
- `apps/api/app/api/projects.py:157-187` — the route declares `UploadFile` and calls `await file.read(settings.asset_max_file_bytes + 1)` at `:170`.
- `apps/api/app/main.py:38-44` — middleware only sets `no-store` for `/api/auth`; there is no request-body limit or multipart limit.
- `apps/web/app/api/[...path]/route.ts:14-22` — the generic proxy does `await request.text()` for every non-GET/HEAD body and forwards that string.
- `apps/web/app/api/models/me/[...path]/route.ts:29-37` — the dedicated model proxy instead forwards `request.body` as a stream.
- `apps/api/app/services/asset_service.py:160-207` — the service receives an already-buffered `bytes` object and validates it in memory before checking quota.

**Technical explanation / reproduction**
FastAPI/Starlette must parse the multipart form before the route function runs. By the time `projects.py:170` executes, the request body has already been consumed by the multipart parser; the `+1` read is a post-parse guard, not a pre-processing limit. Starlette may spool a large part to temporary disk, and the route then holds the bytes in memory. The application’s configured per-file limit is therefore not a request/multipart size limit enforced before application processing.

The generic Next.js proxy is worse for memory: `request.text()` reads the entire body into a JavaScript string before forwarding it. A large multipart upload through `/api/[...path]` can exhaust Next.js worker memory. The dedicated model proxy avoids this by forwarding a stream, which shows the correct pattern for uploads.

A realistic reproduction: submit a multipart request much larger than `asset_max_file_bytes` to `POST /api/projects/me/{slug}/assets` (directly or through `/api/[...path]`), with a valid session/CSRF token. The endpoint should reject before reading/buffering the full body, but the application currently allows the parser/proxy to consume it first. Large concurrent uploads can exhaust memory/disk or cause 502/504 responses.

**Realistic impact**
Memory and temporary-disk exhaustion, cascading service failures, denial of service, and potential cost. It also weakens the stated 50 MiB per-file limit: the limit applies to the decoded file after parsing, not to the size of the request the platform accepts.

**Recommended remediation**
Enforce a request/multipart body limit before parsing at the edge or in ASGI middleware (for example reverse-proxy `client_max_body_size`/equivalent, or an ASGI wrapper that rejects `Content-Length`/streamed bodies above the limit). Add a streaming multipart proxy for project assets, or use a multipart parser with a hard body/part limit. Do not buffer arbitrary request bodies with `request.text()`; use a streaming proxy like the model proxy. Return `413` and `Retry-After` where appropriate. Keep the existing per-file and account quota checks after validation.

---

## 2. Missing protections

### F-03 — No malware scanning or quarantine before public distribution

**Severity:** High  
**Classification:** Missing protection  
**Blocks public launch:** Yes, for public uploads/publicly publishable content

**Location**
- `apps/api/app/services/asset_service.py:160-230` — validates signatures/structure, writes the blob, inserts metadata, and commits; there is no scan state, scanner, or quarantine transition.
- `apps/api/app/services/model_files.py:136-230` — same pattern for owner model uploads: validate, write, commit.
- `apps/api/app/api/projects.py:157-188` and model upload routes — no scan/scan-state dependency.
- `docs/SECURITY.md:337` and `:343` explicitly record residual risk: no malware/virus scanning, no per-asset scan state, no quarantine.

**Technical explanation / reproduction**
An upload with a valid file signature and accepted format is committed and, after the project is published, becomes publicly downloadable/previewable. The code does not run an anti-malware scanner, does not record a `scan_state`/`scan_verdict`, and does not block publication or download until a clean result. There is no staging/scan queue and no fallback when the scanner is unavailable.

A realistic scenario: a user uploads a malicious executable/archived payload inside an accepted 3MF/GLB/STL container or a crafted image/model that passes the current signature checks; the owner publishes the project; other users download it. The platform may distribute the file without scanning it. Malware behavior depends on the file and viewer, but the platform is still distributing untrusted content and accepting legal/reputation/operational risk.

**Realistic impact**
Malware/phishing distribution through the platform, user harm, support burden, legal/compliance exposure, and reputational damage. It also creates a single-owner-content trust problem: any owner can publish a malicious file after a quick validation.

**Recommended remediation**
Add an upload quarantine and scan pipeline: write to a non-public quarantine area, run an on-access/on-upload scanner (for example ClamAV or a managed scanning service), record scan state/version/result, and only move/publish/serve after a clean result. Define failure behavior: fail closed for public uploads, do not silently mark “clean” if scanning is unavailable, and reject/remove files that are flagged. Keep the current signature/format validation. Add tests for clean, infected/flagged, scanner-unavailable, and quarantine-expiry paths. If the platform initially only accepts trusted creators, document that limitation and do not expose broad public uploads until scanning exists.

---

### F-04 — Orphaned blobs and no storage/DB reconciliation

**Severity:** Medium  
**Classification:** Missing protection / operational safety  
**Blocks public launch:** Yes, recommended before public launch (storage exhaustion risk)

**Location**
- `apps/api/app/services/asset_service.py:248-261` — deletes the DB row, commits, then attempts blob deletion and silently ignores failure.
- `apps/api/app/services/model_lifecycle.py:218-236` — logs a failed model/blob cleanup and leaves blobs; comment says an orphan cleanup job is needed.
- `apps/api/app/services/model_files.py:305-342` — model-file deletion can return 500 after the DB row is gone and the blob remains; comments explicitly require orphan cleanup.
- `apps/api/app/services/content.py:386-392` — project deletion logs a failed blob cleanup but keeps the deletion successful.
- `apps/api/app/services/asset_service.py:168-171` and `:199-229` — a crash between blob write and commit/cleanup can leave an orphan.
- `apps/api/app/services/model_files.py:60-93` — quota usage is computed from database rows, so invisible blobs are not counted against the account quota.

**Technical explanation / reproduction**
The application has no scheduled or on-demand reconciliation between storage objects and database rows. If blob deletion fails after the DB commit, the blob remains but is no longer addressable; if the process crashes between write and commit/cleanup, the same can happen. Repeated failures or crashes therefore increase storage usage without increasing the owner’s recorded usage. A forced storage backend failure (permissions, full disk, network/object-store error) demonstrates the orphan.

A realistic reproduction: delete an asset/model while the storage backend denies deletion, or kill the process after the blob write but before commit/cleanup. The API may report success or 500; either way, storage grows and the orphan is not served through an asset ID. Because quota calculations use DB rows, the orphan can consume real capacity without being visible in the user’s quota UI.

**Realistic impact**
Unbounded storage growth, increased infrastructure cost, reduced disk headroom, and a path to service-wide denial of storage. It also complicates backups, restores, and storage migrations because orphan objects may be accidentally restored or deleted.

**Recommended remediation**
Add a read-only reconciliation job that lists storage objects and compares them to active DB rows; classify orphans, missing blobs, duplicates, and size mismatches. Delete or quarantine orphans only with an allowlist/retention policy and alerts; never delete blobs still referenced by a committed row. Add a transaction/outbox or explicit cleanup strategy for write/delete, plus a documented manual recovery procedure. Emit metrics/alerts for orphan count and age. Add tests for failed blob deletion and crash windows where practical.

---

### F-05 — No rate or bandwidth limits on public reads and downloads

**Severity:** Medium  
**Classification:** Missing protection  
**Blocks public launch:** Recommended before public launch; conditional yes if there is no CDN/edge throttling

**Location**
- `apps/api/app/api/auth.py:134-142` and `:195-199`, `:284-288`, `:376`, `:424-428`, `:487`, `:536-540`, `:613` — rate limits are applied to authentication routes only.
- `apps/api/app/services/asset_delivery.py:50-58` — streams an asset with no rate or bandwidth cap.
- `apps/api/app/api/projects.py` / model routes — no visible limiter for public listing/search/download; search and list endpoints are not wrapped by the auth limiter.
- `apps/api/app/services/rate_limit.py:1-7` — process-local limiter; single worker only.

**Technical explanation / reproduction**
A client can repeatedly request public project/asset metadata and large downloads. There is no per-IP/per-user download rate, concurrency limit, or bandwidth cap in the API path. `asset_delivery.stream_asset` reads the file in 64 KiB chunks and writes it directly to the response; the storage backend and network are the only practical limits. Public `unlisted` projects are direct-URL accessible by design, so enumeration/guessing is not the only abuse route.

A realistic reproduction: run a loop of requests against a public project list and a moderately large public asset, or open many parallel download connections. Requests are served at application/storage speed until the client or edge stops them.

**Realistic impact**
Bandwith and storage-backend exhaustion, cost amplification, degraded service for legitimate users, scraping/price or catalog harvesting, and potential denial of service. Download amplification is especially relevant if public assets are large.

**Recommended remediation**
Add per-IP/per-user limits and concurrency limits for public list/search and downloads, with `429`/`Retry-After` and audit/logging. Add optional bandwidth throttling or token-bucket limits, and use a CDN/cache with edge rate limiting for public reads. Consider separate limits for metadata vs large downloads and for authenticated vs anonymous traffic. Keep security-relevant rate limits shared across workers/replicas (Redis/Postgres or edge) if scaling beyond one worker.

---

### F-06 — Missing global security headers

**Severity:** Medium  
**Classification:** Missing protection  
**Blocks public launch:** No; recommended before public launch

**Location**
- `apps/api/app/core/middleware.py` — only CORS and request-ID middleware; no security-header middleware.
- `apps/api/app/main.py` — app creation and auth-only cache middleware; no global CSP/frame/nosniff/referrer/permissions headers.
- `apps/api/app/services/asset_delivery.py:21-36` — asset responses set `X-Content-Type-Options`, `Referrer-Policy`, and `Cross-Origin-Resource-Policy`, but JSON/auth responses do not inherit them.

**Technical explanation / reproduction**
A representative API JSON response from `/api/auth/session`, `/api/projects/{slug}`, or `/api/models` does not include a Content-Security-Policy, `frame-ancestors`/`X-Frame-Options`, global `X-Content-Type-Options: nosniff`, `Referrer-Policy`, or `Permissions-Policy`. HSTS also depends on the HTTPS edge; there is no app-level HSTS. Asset routes have some of these headers, but the rest of the surface does not.

A realistic scenario: a browser sniffs a JSON/HTML-ish response, the application is framed by another origin, or a referrer leaks a token/URL. The impact depends on browser and deployment; missing headers are defense-in-depth, not proof of an exploitable bug on their own.

**Realistic impact**
Increased clickjacking/MIME-sniffing/referrer-leak risk; weaker defense in depth if another layer fails. CSP is especially relevant if any HTML/JS is served by the API or if third-party content is embedded.

**Recommended remediation**
Add a security-header middleware or configure the HTTPS edge: `Content-Security-Policy` appropriate to the app (or a restrictive report-only first), `frame-ancestors 'none'`/`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy` restrictions, and HSTS at the HTTPS edge with a short-lived/rolled-out policy. Ensure asset routes keep `nosniff` and CORP. Do not set HSTS blindly before HTTPS is confirmed.

---

### F-07 — Public JSON responses lack a deliberate no-store/cache policy

**Severity:** Medium  
**Classification:** Missing protection / caching consistency  
**Blocks public launch:** Conditional — yes if a shared CDN/browser cache is used; otherwise recommended

**Location**
- `apps/api/app/main.py:34-44` — `no-store` is applied only to `/api/auth`.
- `apps/api/app/services/asset_delivery.py:32` — binary asset delivery uses `no-store`.
- Public project/model responses (schemas and route handlers in `apps/api/app/api/projects.py`, `models.py`, `creators.py`) do not set `Cache-Control`/`ETag`/`Last-Modified` in the inspected code.
- `docs/SECURITY.md:142` says public delivery is not cached by authorization; that is true for the asset binary route but not explicitly for every public JSON response.

**Technical explanation / reproduction**
After a project is unpublished/deleted or an asset becomes private, a browser or shared cache may retain a previously public JSON response until its heuristic/expiry policy says otherwise. The API does not provide an explicit cache key that includes visibility/status, and it does not invalidate dependent caches on publish/unpublish/delete. Binary assets are no-store, so the main risk is metadata/lists/links rather than the file bytes themselves.

A realistic scenario: publish a project, let a CDN/browser cache `/api/projects/{slug}` or an asset list, then unpublish it. A client that hits the cached response may still see the project as public and may request the asset URL; the asset route itself should return 404 because it re-checks visibility, but the stale metadata/listing can confuse users and leak existence/links for a window.

**Realistic impact**
Stale public visibility/listing, user confusion, potential exposure of delisted project metadata or direct asset links for the cache lifetime, and cache-purge complexity. It is not a substitute for the asset route’s per-request authorization check.

**Recommended remediation**
Define a cache policy per response class: `no-store` for authenticated/session-dependent and visibility-sensitive JSON; short TTL with `ETag`/revalidation for public immutable metadata where safe; and cache keys that include visibility/status or purge on publish/unpublish/delete. Add CDN purge/versioned URLs if a CDN is used. Add tests that unpublish/delete then request through a simulated cache or assert the policy header.

---

### F-08 — Trusted-proxy/client-IP handling is not configured

**Severity:** Medium  
**Classification:** Missing protection / deployment-dependent  
**Blocks public launch:** Conditional — yes behind a reverse proxy/load balancer; not an issue when the app is directly exposed

**Location**
- `apps/api/app/api/auth.py` — `_ip(request)`/`ip_key` uses the client address for rate limits and audit identifiers; `_rate_limit` at `:134-142`.
- `apps/api/app/services/rate_limit.py:1-7` — process-local counters keyed by that IP.
- `apps/api/app/main.py` — no `ProxyHeadersMiddleware`/trusted-proxy configuration is evident.
- `apps/api/app/core/middleware.py` — no proxy/client-IP normalization.

**Technical explanation / reproduction**
If uvicorn/FastAPI runs behind a reverse proxy or load balancer without configured trusted-proxy handling, `request.client.host` is the proxy’s address. All clients then share one rate-limit bucket and one audit IP. Conversely, if the app blindly trusts `X-Forwarded-For`, clients can spoof their IP and evade limits. The current code does not show an explicit trusted-proxy allowlist.

A realistic scenario: deploy behind nginx/ALB/Cloudflare. Login/register/upload rate limits collapse to the proxy IP; one abusive client can lock out all users, or distributed traffic may be undercounted. Audit logs show the proxy IP instead of the real client unless the proxy is trusted and configured.

**Realistic impact**
Rate-limit bypass or accidental global lockout, inaccurate abuse attribution and audit records, and ineffective brute-force/registration protection. Severity depends on the deployment topology.

**Recommended remediation**
Configure trusted proxies explicitly (uvicorn `--proxy-headers --forwarded-allow-ips` only for known proxy addresses, or an application middleware allowlist) and normalize `X-Forwarded-For`/`Forwarded` only from those hops. Do not trust client-supplied headers from untrusted sources. Log both the peer and normalized client IP, and add tests for direct, single-proxy, and spoofed-header cases.

---

### F-09 — No moderation/reporting workflow before wider community use

**Severity:** Medium  
**Classification:** Missing protection / operational safety  
**Blocks public launch:** Before wider community; not necessarily a first closed beta

**Location**
- No report/moderation tables or endpoints are evident in `apps/api/app/api`, `apps/api/app/services`, or `apps/api/app/db/models` from the inspected scope.
- `docs/SECURITY.md` residual-risk sections describe no moderation/reporting workflow.
- Project/model deletion/unpublish exists, but there is no inspected report-to-review queue, enforcement action, or audit workflow for abusive users/content.

**Technical explanation / reproduction**
If a public user publishes a project/model or asset, there is no inspected mechanism for another user to report it, for staff to review a queue, or for automatic takedown/enforcement. Owners can delete/unpublish their own content, but abuse reporting and action workflow are not part of the inspected implementation.

A realistic scenario: a user uploads/ publishes harmful, infringing, or malicious content; other users have no report button/queue; moderation relies on manual monitoring or owner action. There is no inspected evidence of a severity/owner/state model or notification.

**Realistic impact**
Harmful/illegal content remains visible longer, legal/compliance risk, user trust loss, and manual moderation burden. It does not by itself prove an exploit, but it is a prerequisite for a wider community.

**Recommended remediation**
Add a minimal report/moderation domain: report object (reporter, target type/id, reason, details, status), admin review queue, actions (hide/unpublish/takedown/warn/ban), audit events, and preservation/retention rules. Start with a clear policy and an abuse contact; add rate limits/report spam protection. Define what “wider community” means and gate the public launch on the minimum workflow.

---

### F-10 — Docker/CI hardening and supply-chain scanning gaps

**Severity:** Low/Medium  
**Classification:** Missing protection / technical debt  
**Blocks public launch:** No; recommended before public launch

**Location**
- `infrastructure/docker/docker-compose.yml:1-53` — no `read_only`, `cap_drop`, `security_opt`, `user` override (API image does use non-root), or resource limits; secrets are passed through environment variables.
- `infrastructure/docker/Dockerfile.api:1-40` — non-root `appuser`, single worker, no read-only rootfs/cap drops; builds from a Python base and installs a lockfile.
- `.github/workflows/ci.yml` — builds/tests images and runs backend/frontend jobs, but the inspected workflow has no image/container scan, dependency/secret scanning, or explicit hardened-runtime checks.

**Technical explanation / reproduction**
The image is non-root and migrations run at boot, but the container is not configured read-only, with dropped capabilities, `no-new-privileges`, or memory/PID limits. Secrets are environment variables in compose, which can leak through process environments, logs, or `docker inspect` depending on deployment. CI verifies build/tests but does not scan the built image or dependency tree for known vulnerabilities in the inspected workflow.

A realistic scenario: a container compromise or malicious dependency persists more easily without read-only/capability restrictions; a known vulnerable dependency or leaked secret is not caught by the current CI jobs. Severity depends on deployment and whether the host/compose is trusted.

**Realistic impact**
Larger blast radius from a container/runtime compromise, supply-chain risk, and slower detection of vulnerable dependencies. Not a direct remote exploit by itself.

**Recommended remediation**
Add `read_only` with tmpfs for writable paths, `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`, resource limits, and a secret manager/dedicated secrets file rather than plaintext env where possible. Run the API as non-root (already) and ensure writable paths are minimal. Add CI steps for image scanning (Trivy/Grype), dependency/secret scanning (pip-audit, npm audit, gitleaks/trufflehog), and pinned/digested base images where practical. Keep builds reproducible. Do not weaken the existing non-root or lockfile checks.

---

## 3. Improvements and technical debt

### F-11 — Public asset DTO exposes SHA-256 while one document says it does not

**Severity:** Low  
**Classification:** Documentation/information consistency  
**Blocks public launch:** No

**Location**
- `apps/api/app/schemas/asset.py:25` — `AssetBase` includes `sha256`; `AssetPublic` inherits it.
- `apps/api/app/services/asset_service.py` — public asset responses include the DTO; the checksum is computed at `:218`.
- `docs/SECURITY.md:132` — says public responses contain no checksum.
- `docs/SECURITY.md:143` — says public/owner DTOs expose `sha256`.

**Technical explanation / reproduction**
The API includes SHA-256 in public asset JSON. SHA-256 is not a secret and is commonly used for integrity/identification, so this is not a credential or private-key leak. The issue is contradictory documentation: one section claims public responses contain no checksum, another says they do. A user relying on the first statement may believe checksums are internal.

**Realistic impact**
Low. The checksum can aid file identification/poisoning or duplicate detection, but it does not reveal storage keys, paths, or private metadata. The main cost is confusion and an inconsistent security guarantee.

**Recommended remediation**
Remove `sha256` from `AssetPublic` (or all public DTOs) and keep it owner/admin-only, or keep it and correct `docs/SECURITY.md:132` to state that public responses include a non-sensitive SHA-256. Add a documentation test or a clear note. Do not expose storage keys/paths.

### F-12 — Deep content validation and 3MF entry-count limits are not complete

**Severity:** Low/Medium  
**Classification:** Improvements/technical debt  
**Blocks public launch:** No, but recommended before public launch for untrusted files

**Location**
- `apps/api/app/services/asset_validation.py` — existing checks include ZIP/3MF traversal and size limits, GLB JSON chunk parsing, PNG CRC scanning, JPEG/EOI and WebP chunk/header checks, and STL triangle-count sanity checks.
- `apps/api/app/services/asset_validation.py` — the 3MF path reads/validates the model XML after an uncompressed-size check, but the inspected code does not impose a separate cap on the number of ZIP entries or fully parse the 3MF model/schema.
- `asset_validation.py` — image validation checks structure/CRC/headers but does not fully decode every image or validate all decoder-specific edge cases; GLB validates JSON but does not fully validate mesh/index/buffer semantics; STL validation is structural rather than a full mesh repair/security parser.

**Technical explanation / reproduction**
Current validation is better than header-only checking: the 3MF path has a decompression/uncompressed-size guard and model-XML size limit, PNG CRC scanning is implemented, and GLB JSON parsing is present. However, a file can be structurally accepted and still be malformed or adversarial in ways that only a full parser/decoder would catch (for example invalid mesh indices, inconsistent 3MF relationships, unsupported image features, or pathological but syntactically valid structures). A 20 MiB ZIP can also contain a very large number of tiny entries; the uncompressed-size check bounds total expansion, but the number of ZIP entries/central-directory records is not separately capped in the inspected code. This is a resource/robustness gap rather than a demonstrated code-execution or bypass of the current checks.

**Realistic impact**
Higher CPU/memory use during validation, acceptance of files that later fail in viewers or importers, and a larger attack surface for malformed-container handling. For public uploads, combine with quarantine/scanning (F-03).

**Recommended remediation**
Add explicit limits for ZIP entry count/central-directory size and use streaming/bounded parsing where possible. Add stronger parsers or full bounded decoding for formats where feasible (image decode with dimensions/pixel limits, GLB mesh/buffer validation, 3MF relationship/model checks). Treat “accepted by signature” as “structurally plausible,” not “safe”; combine with malware scanning and quota/cleanup. Add regression tests for malformed/crafted fixtures and for entry-count/resource limits.

### F-13 — Backup/restore and recovery have not been exercised

**Severity:** Low  
**Classification:** Improvements/technical debt / operational risk  
**Blocks public launch:** Conditional — recommended before public launch; not a code vulnerability

**Location**
- `infrastructure/docker/docker-compose.yml:1-53` — named volumes for PostgreSQL and assets; no backup/restore commands or evidence of a tested restore in the inspected workflow.
- `apps/api/app/services/asset_service.py:168-171`, `model_lifecycle.py:218-236`, `model_files.py:305-342`, `content.py:386-392` — orphan/blob cleanup assumptions depend on storage and DB consistency.
- `.github/workflows/ci.yml` — CI builds/tests; the inspected workflow does not include a backup/restore drill.

**Technical explanation / reproduction**
The deployment uses named volumes and a database, but the audit did not find a restore procedure or a test that restores both database and asset storage to a consistent state. Orphan cleanup and deletion-failure behavior make consistency important: a restore that brings back an old DB while new blobs are missing, or vice versa, can produce missing files or orphans.

A realistic scenario: a bad migration, accidental deletion, or storage loss forces a restore; without a tested procedure and consistency checks, the platform may return missing assets, leak orphans, or require manual reconciliation. This is an operational risk, not a demonstrated remote vulnerability.

**Recommended remediation**
Define backup scope (DB, asset storage, secrets/config), schedule, encryption, retention, and restore ownership. Run a restore drill into a scratch environment and verify row counts, asset availability, checksums, and orphan reconciliation. Automate or document the procedure; include it in the pre-launch checklist. Test migrations forward and backward where supported, and coordinate backups with migrations/deploys.

### F-14 — Test coverage gaps for the confirmed concurrency/cache/cleanup paths

**Severity:** Low  
**Classification:** Improvements/technical debt  
**Blocks public launch:** No; required as part of remediation for F-01/F-04/F-07

**Location**
- `apps/api/tests/test_model_files.py:1124-1157` covers model-upload concurrency, but there is no equivalent project-asset concurrency test.
- The inspected suite covers auth/session/CSRF/authorization/asset validation and cleanup basics, but not a project-asset quota race, public JSON cache policy after unpublish, or storage/DB orphan reconciliation.
- `apps/api/tests/test_security.py` and `apps/api/tests/test_project_assets.py` pass, but absence of a test is not proof that a path is unsafe.

**Technical explanation / reproduction**
The model path has a concurrency regression test; the project-asset path lacks one. Cleanup tests may cover successful deletion but not forced blob-delete failures or crash windows. Cache behavior is asserted through headers in some places but not an end-to-end unpublish/re-request cache scenario.

**Realistic impact**
Regressions can reintroduce quota bypasses or invisible storage growth without CI notice. This is a maintainability/resilience gap.

**Recommended remediation**
Add regression tests for F-01 (project-asset concurrency), F-04 (forced blob-delete failure and reconciliation), F-07 (cache policy/visibility invalidation), and F-02 (oversized request rejection before buffering, if a test harness can exercise the proxy/middleware). Keep tests deterministic and avoid weakening authorization/quota assertions.

---

## 4. Items already adequately protected (for this audit)

These were inspected and treated as adequately protected for the relevant scope, subject to the deployment/configuration caveats noted above:

- **Passwords and account enumeration:** Argon2id password hashing; dummy verification for unknown logins; generic duplicate-registration and password-reset responses; no password/session/token raw secrets in responses or logs in the inspected paths (`apps/api/app/api/auth.py`, `apps/api/app/services/auth.py`, `apps/api/app/services/email.py`).
- **Sessions and tokens:** session token hashed at rest, idle/absolute expiry, revocation on logout/password change/reset, one-time verification/reset tokens, cookie `HttpOnly`/`SameSite=Lax`, `Secure`/production cookie policy and `__Host-` naming in production (`apps/api/app/services/auth.py:71-127`, `apps/api/app/api/auth.py:73-131`).
- **CSRF:** cookie-authenticated state-changing routes require `X-CSRF-Token` and compare with `secrets.compare_digest`; missing/wrong tokens return 403 without resource details (`apps/api/app/api/auth.py:129-131,164-168`; project/model mutation routes use `require_csrf_session`).
- **Authorization/ownership:** owner-scoped queries for creators/projects/assets; foreign/nonexistent resources generally return 404; public detail/list predicates require published plus public/unlisted visibility; asset download/preview re-checks project visibility on every request (`apps/api/app/services/asset_service.py:264-288`; `docs/SECURITY.md:124-147`; tests cover the attack matrix).
- **Public DTO leakage:** public creator/project/asset schemas are allowlisted; tests assert exact public key sets. Known exception: `sha256` is present in the public asset DTO and is documented inconsistently (F-11).
- **Upload validation basics:** extension allowlist, magic-byte/content sniffing, traversal rejection for 3MF entries, 3MF uncompressed/model-XML size limits, GLB JSON parsing, PNG CRC scanning, JPEG/WebP structural checks, and STL triangle-count sanity checks (`apps/api/app/services/asset_validation.py`; `docs/SECURITY.md:144`). These reduce simple spoofing/malformed-file cases but are not a substitute for full decoders/scanning (F-12, F-03).
- **Model-upload concurrency:** model files use a per-user quota lock and re-check quota under the lock; `test_concurrent_uploads_never_exceed_account_quota` covers the model path (`apps/api/app/services/model_files.py:96-101,171-176`; `apps/api/tests/test_model_files.py:1124-1157`). The project-asset path lacks the equivalent (F-01).
- **Cleanup/transaction behavior:** blob-before-commit and commit-failure cleanup are implemented for the normal paths; validation/quota failures generally leave no row/blob. This is best-effort and has the orphan/reconciliation gaps in F-04, not a guarantee under crashes/backend failures.
- **Audit/log hygiene:** audit events are recorded for important auth/account actions; email-send failures are logged without message bodies/token content in the inspected paths; request IDs and structured logs are used. Sensitive values should still be reviewed in production log sinks and error trackers.
- **Deployment basics:** API image runs as non-root; production configuration guards for secrets/database/email/HTTPS are present; compose publishes API/Postgres on localhost by default; Docker image build and health/data checks are part of CI (`Dockerfile.api`, `docker-compose.yml`, `ci.yml`). These are baseline controls, not a complete hardening/restore program (F-10, F-13).

---

## 5. Verification performed

- Reviewed the current code at `718544d` on `main`, including `apps/api/app/services/asset_service.py`, `asset_validation.py`, `model_files.py`, `model_lifecycle.py`, `content.py`, `apps/api/app/api/projects.py`, `apps/api/app/api/auth.py`, `apps/api/app/main.py`, `apps/api/app/core/middleware.py`, `apps/web/app/api/[...path]/route.ts`, and the model streaming proxy.
- Ran the API test suite locally with `EMAIL_MODE=none`:
  - **217 passed, 1 skipped** (full API suite; 218 collected, one migration test skipped without `TEST_DATABASE_URL`).
  - Targeted `tests/test_security.py` and `tests/test_project_assets.py`: **61 passed**.
- With the shell’s `EMAIL_MODE=console_file`, four unrelated email-delivery tests expected `503` fail because the console outbox is active; this is environment/test-isolation noise, not a 1.9A code finding. The full suite was green with `EMAIL_MODE=none`.
- No application code was changed for this audit; the deliverable is this report. CI status must be verified after the report is committed/pushed; this report should not be treated as a launch approval until the required fixes and CI are complete.

## 6. Recommended order of work

1. F-01: project-asset quota lock/reservation + concurrency test.
2. F-02: pre-parse request/multipart limit and streaming project-asset proxy; remove `request.text()` for upload paths.
3. F-03: quarantine/scan pipeline or a documented trusted-upload-only posture for public content.
4. F-04: storage/DB reconciliation, orphan alerting, cleanup recovery procedure.
5. F-05/F-06/F-07: public rate/bandwidth limits, security headers, and explicit cache policy.
6. F-08: trusted-proxy/client-IP configuration; F-09: minimal moderation/reporting before wider community.
7. F-10/F-11/F-12/F-13/F-14: hardening, documentation consistency, deeper validation, restore drill, and regression tests.

Do not treat CI passing as proof that the remaining High/Medium items are fixed; the report separates confirmed defects, missing protections, and technical debt.