# Verification report — FORMNEXA (PHASE 0 + audit fixes)

**Date:** 2026-12-07
**Scope:** current FORMNEXA project, technical audit fixes, no new homepage or product features. PHASE 1 is not started.
**Status:** technical base verified locally. CI is not executed on GitHub yet; Docker daemon/compose-up and production deployment are not available/performed in this environment. See "Not verified" below.

## Result

| Area | Check | Result |
| --- | --- | --- |
| Backend tests | `cd apps/api && uv run pytest -q` | **25 passed, 1 skipped** (26 collected) |
| PostgreSQL migration test | `TEST_DATABASE_URL=... uv run pytest -q -m postgres` | **1 passed** |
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
| CI workflow | YAML parse; 3 jobs, 7/5/3 steps | valid syntax; GitHub Actions not run locally |

## What was changed

- **Backend hardening:** production guard for `SECRET_KEY` (≥32 chars, not a placeholder), unique DB password, no wildcard CORS in production; CORS allow-list middleware; Alembic relative paths and `DATABASE_URL`; migration init with 5 authors (including `Proprietary`), 6 categories, 5 licenses, 4 models, unique `ix_categories_slug`, SQLite/PostgreSQL compatibility, `downgrade`; removed the nonexistent `uvicorn-standard` from the lockfile; entrypoint runs migrations before uvicorn; Dockerfile runs as `appuser` with `--workers 4`; compose requires secrets and uses PostgreSQL 17.
- **Tests:** 5 test files + `conftest.py` for health, database/seeds, API search/filter, security guards/CORS and migrations (SQLite from another cwd, downgrade/reupgrade, PostgreSQL marker); `pythonpath = ["."]` fixes `uv run pytest`.
- **Frontend:** server-rendered home with a native GET form; new dynamic `/explore` with `q`/`category`, results, empty and API-error states; corrected Czech text; removed fake counts and nonexistent "Collections" links; removed `next/font/google`; Tailwind 4 with `postcss.config.mjs`, imported `globals.css`, fixed invalid selector; flat ESLint config; TypeScript 6.0.3 + `typescript-eslint` 8.74.0 (TS 7.0 is not supported by the pinned ESLint stack).
- **CI:** `.github/workflows/ci.yml` with backend (SQLite + PostgreSQL migration), frontend (`npm ci`, lint, typecheck, build, homepage checks) and Docker (image build, PostgreSQL 17, health, 4 models) jobs. Dummy values only, no production secrets, `permissions: contents: read`.
- **Docs:** `README.md`, `REPORT.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, new `docs/SECURITY.md`, new `docs/AUDIT_FIX_REPORT.md` with per-finding original state, fix, files, test result and remaining issues.

## Environment

- Podman 6.2.1; Docker Compose 5.8.1; Docker daemon not usable (`permission denied` on `/var/run/docker.sock`).
- PostgreSQL 17-alpine for the image run; `pgserver` PostgreSQL 16.2 for the embedded migration test; SQLite for the default suite.
- Python 3.11.17 in `apps/api/.venv` (system Python 3.14.9 is not the app runtime); uv 0.13.13.
- Node 26.13.1 / npm 11.20.0 locally; CI uses Node 22.
- PostgreSQL migration test: 1 passed with a fresh empty `pgserver` database.

## Not verified / blocked

- **GitHub Actions:** the workflow is syntactically valid, but no GitHub runner is available here. The first push will run it; I cannot claim CI passed.
- **Docker daemon / `docker compose up`:** the Docker daemon is not accessible locally, so the image was built/run with Podman and compose was validated with `docker compose config`, not `up`.
- **CI Docker job:** not run on GitHub; local equivalent is Podman + PostgreSQL 17.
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
- **After push:** watch the first GitHub Actions run; fix any job failure from the logs. Only then start PHASE 1.
- **Before production:** secrets in a secret manager, explicit CORS, separate migration job, reverse-proxy/WAF, rate limiting, authentication/authorization if writes/uploads are added.

## Next step

Push the commit(s) to `origin` (`Hacktor1/FORMNEXA`, branch `main`) and verify the GitHub Actions results. Do not start PHASE 1 until the technical base is confirmed by CI.
