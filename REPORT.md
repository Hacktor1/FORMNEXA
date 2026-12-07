# Verification report — FORMNEXA (PHASE 0 + audit fixes)

**Date:** 2026-12-07
**Scope:** current FORMNEXA project, technical audit fixes, no new homepage or product features. PHASE 1 is not started.
**Status:** technical base verified locally and on GitHub: final hardening commit `5ed4288` (run 47881621814) passed all three jobs; the earlier CI fix commit `ef178f2` (run 47867928706) also passed. The local Docker daemon/compose-up and production deployment are not available/performed in this environment. See "Not verified" below.

## Result

| Area | Check | Result |
| --- | --- | --- |
| Backend tests | `cd apps/api && uv run pytest -q` | **29 passed, 1 skipped** (30 collected) |
| Env example placeholders | Production config tests reading `.env.example` | `change...only`/`change...ring` rejected; valid unique values accepted |
| Frontend runtime API URL | Clean build with `API_BASE_URL=18081`, `next start` with `18082` | served `mock-b` (not `mock-a`); no client-chunk leaks |
| Frontend error state | `next start` with closed API port `19999` | error state preserved; no internal URL in HTML |
| PostgreSQL migration test (17) | `TEST_DATABASE_URL=... uv run pytest -q -m postgres` (Podman `postgres:17-alpine`) | **1 passed** |
| Docker build/run (17) | image build + container on PostgreSQL 17 | migrations complete, `/healthz` 200, `/api/models` 4, `appuser` |
| Frontend install | `npm ci` in `apps/web` | OK |
| Frontend lint | `npm run lint` | **0** errors/warnings |
| Frontend typecheck | `npm run typecheck` (`tsc --noEmit`, strict) | **0** |
| Frontend build | `npm run build` (Next 16.4.6) | **0** |
| Homepage HTTP | `GET /` | 200; header, native GET form, 6 categories, CSS link; no "Tisíce", no "Kolekce", no Google Fonts, no `onSubmit` |
| Explore/search | `/explore?q=rack`, `?category=robotics`, `?q=neexistuje`, `?category=tools` | 1 result / 1 result / empty state / 0 |
| API down/up | page with API stopped, then restarted | "API není dostupné / Zkontrolujte, že běží FastAPI" → data again |
| CORS | allowed and denied origins | 2 allowed (`localhost:3000`, `127.0.0.1:3000`); `evil.example` gets no `access-control-allow-origin` |
| Docker build | `podman build -f infrastructure/docker/Dockerfile.api .` | OK (~233 MB) |
| Docker run/health/data | Podman + PostgreSQL 17, `RUN_MIGRATIONS=true` | `/healthz` 200; `/api/models` 4 models; runs as `appuser` (`uid=1000`); restart idempotent |
| Docker negative tests | missing/short/placeholder `SECRET_KEY`, default DB password, CORS `*` | all exit 1 with a clear error |
| Compose config | `docker compose config` | errors when `SECRET_KEY`/`POSTGRES_PASSWORD` are missing; correct `DATABASE_URL`/`RUN_MIGRATIONS` with values |
| Lockfile | clean venv from `requirements.lock.txt` | 18 packages; backend tests pass |
| CI workflow | YAML parse; 3 jobs, 7/5/3 steps; final GitHub Actions run 47881621814 (`5ed4288`); earlier run 47867928706 (`ef178f2`) | valid syntax; all three jobs passed in both runs |
| CI backend install | `cd apps/api && pip install -r ../../requirements.lock.txt` | 18 direct lockfile requirements satisfied; no errors |
| CI workflow contract | `yaml.safe_load` + parsed job comparison vs `HEAD` | 3 jobs; frontend/docker unchanged; cache path repo-relative; install path fixed |

## CI fix verification (2026-12-07)

*This section records the earlier CI fix (`ef178f2`, run 47867928706). The final hardening commit `5ed4288` was verified by run 47881621814 (see "Final CI verification" above).*

### Change

- `.github/workflows/ci.yml`: the backend install now uses the repository-root lockfile from the `apps/api` working directory: `pip install -r ../../requirements.lock.txt`.
- `cache-dependency-path` remains `requirements.lock.txt`. `actions/setup-python` resolves cache paths relative to the repository root, not to `defaults.run.working-directory`; changing it to `../../...` would point outside the repo. Verified against the setup-python caching ADR. No workflow structure or PostgreSQL service changes.
- `docs/SECURITY.md`, `docs/ARCHITECTURE.md` and `README.md` now say single-stage / no build stage. `infrastructure/docker/Dockerfile.api` was not changed: it is a single `FROM python:3.11-slim-bookworm` stage with runtime dependencies installed from the lockfile, the app copied, `appuser` created and the entrypoint set.

### Commands and results

| Command / check | Result |
| --- | --- |
| `cd apps/api && .venv/bin/python -m pip install --upgrade pip && .venv/bin/python -m pip install -r ../../requirements.lock.txt` | pip 26.3 installed; all 18 direct lockfile requirements already satisfied; no errors |
| `cd apps/api && .venv/bin/python -m pytest -q` | **25 passed, 1 skipped** (26 collected; the skip is the PostgreSQL marker) |
| Podman `postgres:17-alpine` on `127.0.0.1:55433`; `TEST_DATABASE_URL='postgresql+psycopg://formnexa:***@127.0.0.1:55433/formnexa' .venv/bin/python -m pytest -q -m postgres` | **1 passed** |
| `yaml.safe_load` on `.github/workflows/ci.yml` | 3 jobs: backend, frontend, docker |
| Parsed job comparison against `HEAD:.github/workflows/ci.yml` | `frontend unchanged: True`; `docker unchanged: True` |
| `git diff --check` | clean |
| Case-insensitive search for `multi[- ]stage` | 0 remaining claims after the README/SECURITY/ARCHITECTURE updates |
| GitHub Actions run 47867928706 (commit ef178f2) | **success** — backend, frontend and Docker jobs all passed; <https://github.com/Hacktor1/FORMNEXA/actions/runs/47867928706> |

### CI result and remaining notes

- **GitHub Actions:** run 47867928706 (commit ef178f2) passed: backend, frontend and Docker jobs all succeeded. This report update is docs-only and does not change the workflow.
- **Frontend/Docker CI jobs:** executed and passed in run 47867928706; the workflow job definitions were also compared as unchanged against HEAD.
- **PostgreSQL service:** the GitHub backend job ran its `postgres:17-alpine` service and the migration test passed in run 47867928706; the local Podman `postgres:17-alpine` run is a separate local check.

## Final hardening (second pass, 2026-12-07)

This pass closes the three remaining PHASE 0 findings. The detailed per-finding report is in `docs/AUDIT_FIX_REPORT.md` section 2.10.

| Finding | Fix | Actual verification |
| --- | --- | --- |
| Production config accepted `change...only` / `change...ring` from `.env.example` | `config.py` registers `_ENV_PLACEHOLDERS` in both `_PLACEHOLDER_SECRETS` and `_DEFAULT_DB_PASSWORDS`; new tests read the template, assert registration, reject both placeholders and accept unique values. | `pytest -q` → **29 passed, 1 skipped** (30); targeted `-k "env_example or accepts_unique"` → **4 passed**; PostgreSQL 17 migration → **1 passed**. |
| Frontend embedded `NEXT_PUBLIC_API_URL` at build time | `/explore` reads `API_BASE_URL` per request in the server component and passes it to `fetchModels`; no `NEXT_PUBLIC_*`; error copy no longer prints the URL. | Clean build with `18081`, `next start` with `18082`: `/explore?q=runtime` served `mock-b`, not `mock-a`; client chunks had no `18081`/`18082`/`127.0.0.1:1808`; closed port `19999` kept the error state with no URL in HTML. |
| README claimed author search; API searches slug/title/description | Corrected the README and the `/explore` copy to the actual implementation; no search feature was added (accurate documentation preferred over scope creep). | API search tests pass; real `/explore?q=rack` → 1 result (`Modular Electronics Rack`), empty query → empty state, `/explore` → full list. |

Also checked: Dockerfile entrypoint path (`/usr/local/bin/formnexa-entrypoint`), `.env.example` placeholder comments, `.gitignore`/tracked files (no `.env`, `node_modules`, `.next`, DB files), and the frontend/backend variable names (`API_BASE_URL` vs `DATABASE_URL`/`SECRET_KEY`/`CORS_ORIGINS`). Docker image build/run on PostgreSQL 17: migrations complete, `/healthz` 200, `/api/models` 4, runs as `uid=1000(appuser)`.

### Final CI verification

The final hardening commit `5ed4288` was pushed to `main`; GitHub Actions run 47881621814 (<https://github.com/Hacktor1/FORMNEXA/actions/runs/47881621814>) passed all three jobs: Frontend 22s, Backend 29s, Docker 47s. The earlier CI fix commit `ef178f2` was verified by run 47867928706 (<https://github.com/Hacktor1/FORMNEXA/actions/runs/47867928706>), which also passed all three jobs. The workflow itself was not changed in the final hardening commit.

## What was changed

- **Backend hardening:** production guard for `SECRET_KEY` (≥32 chars, not a placeholder), unique DB password, no wildcard CORS in production; CORS allow-list middleware; Alembic relative paths and `DATABASE_URL`; migration init with 5 authors (including `Proprietary`), 6 categories, 5 licenses, 4 models, unique `ix_categories_slug`, SQLite/PostgreSQL compatibility, `downgrade`; removed the nonexistent `uvicorn-standard` from the lockfile; entrypoint runs migrations before uvicorn; Dockerfile runs as `appuser` with `--workers 4`; compose requires secrets and uses PostgreSQL 17.
- **Tests:** 5 test files + `conftest.py` for health, database/seeds, API search/filter, security guards/CORS and migrations (SQLite from another cwd, downgrade/reupgrade, PostgreSQL marker); `pythonpath = ["."]` fixes `uv run pytest`.
- **Frontend:** server-rendered home with a native GET form; new dynamic `/explore` with `q`/`category`, results, empty and API-error states; corrected Czech text; removed fake counts and nonexistent "Collections" links; removed `next/font/google`; Tailwind 4 with `postcss.config.mjs`, imported `globals.css`, fixed invalid selector; flat ESLint config; TypeScript 6.0.3 + `typescript-eslint` 8.74.0 (TS 7.0 is not supported by the pinned ESLint stack).
- **CI:** `.github/workflows/ci.yml` with backend (SQLite + PostgreSQL migration), frontend (`npm ci`, lint, typecheck, build, homepage checks) and Docker (image build, PostgreSQL 17, health, 4 models) jobs. Dummy values only, no production secrets, `permissions: contents: read`.
- **CI fix:** backend install path corrected to `../../requirements.lock.txt`; `cache-dependency-path` verified as repo-relative `requirements.lock.txt` and left unchanged; no other workflow or PostgreSQL changes. GitHub Actions run 47867928706 passed for the fix commit.
- **Final hardening:** production placeholder sets include every `.env.example` value (`change...only`, `change...ring`); `/explore` reads runtime `API_BASE_URL` (no `NEXT_PUBLIC_*`, no URL in the client or the error HTML); README and UI search copy now match slug/title/description; docs and the Dockerfile entrypoint path were corrected; `.env.example` comments state that the placeholders are rejected.
- **Docs:** `README.md`, `REPORT.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, new `docs/SECURITY.md`, new `docs/AUDIT_FIX_REPORT.md` with per-finding original state, fix, files, test result and remaining issues.
- **Docs accuracy:** `README.md`, `docs/SECURITY.md` and `docs/ARCHITECTURE.md` now state the single-stage Dockerfile (no build stage); the Dockerfile was not changed.

## Environment

- Podman 6.2.1; Docker Compose 5.8.1; Docker daemon not usable (`permission denied` on `/var/run/docker.sock`).
- PostgreSQL 17-alpine for the image run; `pgserver` PostgreSQL 16.2 for the embedded migration test; SQLite for the default suite.
- Python 3.11.17 in `apps/api/.venv` (system Python 3.14.9 is not the app runtime); uv 0.13.13.
- Node 26.13.1 / npm 11.20.0 locally; CI uses Node 22.
- PostgreSQL migration test: 1 passed with a fresh empty Podman `postgres:17-alpine` database; an earlier run used a fresh `pgserver` 16.2 database.

## Not verified / blocked

- **GitHub Actions:** final hardening commit `5ed4288` is on `main`; run 47881621814 passed all three jobs. The earlier code fix `ef178f2` was verified by run 47867928706. Nothing is blocked by CI.
- **Docker daemon / `docker compose up`:** the Docker daemon is not accessible locally, so the image was built/run with Podman and compose was validated with `docker compose config`, not `up`.
- **CI Docker job:** ran and passed on GitHub in the final run 47881621814 (and in the earlier run 47867928706); the local Docker daemon is still unavailable, so the local image checks use Podman + PostgreSQL 17.
- **Production deployment:** not performed. The configuration is ready for secret injection and a migration job.
- **`count` semantics:** `/api/models` returns up to `limit` (default 100) rows; `count` is the number in the response, not a total. Add pagination/total when the catalogue grows.
- **Migrations on replicas:** the entrypoint runs `alembic upgrade head` in each API container. For multiple replicas, run migrations as a separate one-shot job with a lock.
- **No auth/rate limiting/upload:** PHASE 0 is a public read catalogue; these are documented residual risks in `docs/SECURITY.md`, not implemented features.
- **TypeScript 7.0.2 → 6.0.3:** a dev-tooling downgrade to satisfy `typescript-eslint` 8.74.0; it is not a runtime change.

## Known issues

No open failures in the verified paths. The residual limitations are the ones above and are documented in `docs/AUDIT_FIX_REPORT.md` and `docs/SECURITY.md`.

## What is left

- **PHASE 1 (design system):** not started, per the explicit instruction to stop after the technical base is verified.
- **New homepage/product features:** not implemented, per the instruction to fix the current project rather than start a new homepage.
- **After push:** the final hardening commit `5ed4288` was pushed; GitHub Actions run 47881621814 passed with no job failures. The earlier run 47867928706 passed for the CI fix. PHASE 1 awaits further instructions.
- **Before production:** secrets in a secret manager, explicit CORS, separate migration job, reverse-proxy/WAF, rate limiting, authentication/authorization if writes/uploads are added.

## Next step

The final hardening commit `5ed4288` was pushed to `main`; GitHub Actions run 47881621814 passed all three jobs. The earlier CI fix `ef178f2` was verified by run 47867928706. Stop here per the instruction; PHASE 1 is not started.
