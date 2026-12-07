# FORMNEXA — Architecture (PHASE 0 + audit fixes)

**Status:** PHASE 0 foundation plus technical audit fixes. PHASE 1 (design system) is not started.

## 1. Overview

FastAPI API + Next.js App Router front end, PostgreSQL 17 in Docker / SQLite locally, and Alembic migrations. The home page and `/explore` are server components; search is a native GET form, so it works without client-side JavaScript. The API exposes `/healthz` and `/api/models`.

## 2. Directory structure

```text
formnexa/
├── apps/
│   ├── api/
│   │   ├── app/
│   │   │   ├── api/             # health.py, models.py, router group
│   │   │   ├── core/            # config.py, middleware.py
│   │   │   └── db/              # session.py, models.py, alembic/
│   │   ├── tests/               # 5 test files + conftest.py
│   │   ├── alembic.ini
│   │   └── pyproject.toml
│   └── web/
│       ├── app/
│       │   ├── page.tsx         # server component + native GET form
│       │   └── explore/page.tsx # dynamic filtered results
│       ├── package.json / package-lock.json
│       ├── tsconfig.json
│       ├── postcss.config.mjs
│       └── eslint.config.mjs
├── infrastructure/docker/
│   ├── Dockerfile.api
│   ├── entrypoint.sh
│   └── docker-compose.yml
├── docs/
│   ├── AUDIT_FIX_REPORT.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   └── SECURITY.md
├── .github/workflows/ci.yml
├── requirements.lock.txt
├── uv.lock
├── pyproject.toml
└── README.md / REPORT.md
```

## 3. Runtime and data flow

1. Browser requests `/` or `/explore`.
2. The Next server component fetches `GET /api/models?q=&category=` server-side with `API_BASE_URL` from the runtime environment. It is not a `NEXT_PUBLIC_*` variable, so the API URL is not embedded in the client JavaScript and can be changed without a rebuild.
3. FastAPI validates `q` (case-insensitive), `category` (slug) and `limit` (1–500, default 100); SQLAlchemy queries the database; the response is `{count, models}`.
4. Next renders results, an empty state or an API error; `/explore` is `force-dynamic` and preserves filters.
5. On a fresh container, the entrypoint runs `alembic upgrade head` when `RUN_MIGRATIONS=true`, then starts uvicorn with 4 workers as `appuser`.

## 4. API

| Method | Path | Behavior |
|---|---|---|
| GET | `/healthz` | Status/service/environment, database reachability, request id, response time |
| GET | `/api/models` | `q`, `category`, `limit`; response `count` + `models` |

The API is a read-only catalogue in PHASE 0: no writes, uploads or authentication.

## 5. Data layer

Seven entities: authors, categories, licenses, models, model_files, collections, collection_models. The full schema and seed are in [`DATABASE.md`](DATABASE.md). Migration `0001_init` creates the tables, the unique `ix_categories_slug` index, the 5-author / 6-category / 5-license / 4-model seed and a `downgrade`.

## 6. Docker / deployment

- Single-stage `Dockerfile.api` (no build stage); non-«redacted:secret-source» `appuser`; `ENTRYPOINT ["/usr/local/bin/formnexa-entrypoint"]`; `RUN_MIGRATIONS`; uvicorn `--workers 4`; `/healthz` healthcheck.
- `docker-compose.yml`: PostgreSQL 17-alpine, healthcheck, `depends_on: service_healthy`, required `SECRET_KEY`/`POSTGRES_PASSWORD` (`:?`), API published on `127.0.0.1:8000`.
- Verified with Podman (build/run/health/data) because the local Docker daemon is not usable; compose config was validated with `docker compose config`.
- The image does not contain a production secret; `.env` is ignored.

## 7. Frontend

- `app/page.tsx`: server component with a native `<form action="/explore" method="get">`; no fake counts; no "Collections" links to nonexistent routes.
- `app/explore/page.tsx`: `force-dynamic`, server-side fetch, results / empty / error states, preserves filters. It reads the non-public `API_BASE_URL` variable at request time (not a `NEXT_PUBLIC_*` value), so the internal API URL is not exposed in client JS.
- Tailwind 4 with `postcss.config.mjs`, imported `globals.css`, no Google Fonts; flat ESLint; TypeScript strict.

## 8. CI and verification

`.github/workflows/ci.yml` has backend (SQLite + PostgreSQL migration), frontend (`npm ci`, lint, typecheck, build, homepage checks) and Docker (image build, PostgreSQL 17, health, 4 models) jobs. Dummy values only; `permissions: contents: read`.

Local results: backend 29 passed + 1 skipped (30), PostgreSQL 17 migration 1 passed, frontend lint/typecheck/build 0, runtime API URL test (build with one URL, run with another: served the runtime data, no client-chunk leaks, error state preserved), HTTP pages/filters/CORS, Docker build/run/health/data against PostgreSQL 17, lockfile 18 packages. The workflow is YAML-valid; GitHub Actions final run 47881621814 (commit `5ed4288`) passed, and the earlier CI-fix run 47867928706 (`ef178f2`) also passed.

## 9. Known limitations

- CI ran on GitHub in the final run 47881621814 (commit `5ed4288`) and passed; the earlier CI-fix run 47867928706 (`ef178f2`) also passed. The local Docker daemon/compose-up is not available (Podman used); production deployment was not performed.
- `count` is the page size, not a total; there is no pagination.
- Migrations run in every API replica; for scale, use a separate one-shot migration job.
- No auth, rate limiting or upload in PHASE 0; documented residual risks.
- TypeScript 7.0.2 → 6.0.3 is a dev-tooling downgrade for `typescript-eslint` 8.74.
- `model_files`, `collections` and `collection_models` are empty in the seed.

## 10. What's next

- PHASE 1 design system: not started.
- New homepage/product features: not implemented per the instruction.
- After push: run/watch CI; fix failures; then start PHASE 1.
