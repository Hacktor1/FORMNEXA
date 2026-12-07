# FORMNEXA

FORMNEXA is a model discovery platform for 3D printable products: search a
catalogue of models by slug, title or description (plus a category filter),
with a clear API and a small, dependency-light web front end. It is not a simple STL
catalogue — it is designed to become a product with collections, file
provenance and licensing metadata.

**Status:** PHASE 0 foundation plus the technical audit fixes. The API,
migration, Docker image and web UI are verified locally; PHASE 1 (design
system) is **not** started.

## What is implemented

- **API (FastAPI):** `GET /healthz` reports service/database health.
  `GET /api/models` accepts `q` (case-insensitive search across `slug`,
  `title` and `description`), `category` (category slug) and
  `limit` (1–500, default 100) and returns
  `count` and `models`. The seed contains 4 models:
  `starter-robot-arm`, `desktop-calculator`, `smart-lock`, `modular-rack`.
- **Web (Next.js App Router + React):** `/` is a server component with a
  native GET form (`action="/explore" method="get"`, no JavaScript required
  for search). `/explore` is dynamic, accepts the same filters, and renders
  results, an empty state and an API-error state. The UI shows real data
  only; there are no fake model counts.
- **Data:** SQLAlchemy + Alembic. PostgreSQL 17 in Docker; SQLite locally.
  Migration `0001_init` creates the seven entities (`authors`, `categories`,
  `licenses`, `models`, `model_files`, `collections`, `collection_models`),
  seeds 5 authors, 6 categories, 5 licenses and 4 models, and creates a
  unique `ix_categories_slug` index.
- **Docker:** single-stage API image (no build stage), non-«redacted:secret-source» `appuser`,
  `ENTRYPOINT` that runs `alembic upgrade head` when `RUN_MIGRATIONS=true`,
  uvicorn with 4 workers, a `/healthz` healthcheck, and a compose file with
  PostgreSQL 17 plus `depends_on: service_healthy`.
- **Security:** production rejects a missing/short/placeholder `SECRET_KEY`
  (including every `.env.example` placeholder), a common or placeholder
  database password and a CORS wildcard; CORS uses an explicit
  allow-list from `CORS_ORIGINS`; `.env` is ignored and `.env.example`
  contains placeholders only.
- **Tests/CI:** 29 passed + 1 skipped on SQLite (30 collected), 1 PostgreSQL migration
  test, frontend lint/typecheck/build, and a GitHub Actions workflow with
  backend, frontend and Docker jobs. CI uses dummy values only.

## Quick start

### Backend

```bash
cd apps/api
uv sync --extra dev
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

The API is then on `http://127.0.0.1:8000`. Health:
`http://127.0.0.1:8000/healthz`.

### Frontend

```bash
cd apps/web
npm ci
npm run dev
```

Open `http://localhost:3000`. The API address is read from the non-public
`API_BASE_URL` variable by `/explore` at request time. Set it in the
environment where Next.js runs, e.g.
`API_BASE_URL=http://127.0.0.1:8000 npm run dev`; no rebuild is needed to
change it. For `next start`, set the same variable in the runtime
environment. Do not use `NEXT_PUBLIC_API_URL` for this — it would embed the
address in the client JavaScript.

### Docker Compose

```bash
cp .env.example .env   # set SECRET_KEY and POSTGRES_PASSWORD
docker compose -f infrastructure/docker/docker-compose.yml up --build
```

Open `http://127.0.0.1:8000/healthz`. Compose requires both variables
(`POSTGRES_PASSWORD` and `SECRET_KEY`) and publishes the API on
`127.0.0.1:8000`. A Docker daemon is required for this path; on this host
Docker is not usable, and the image was verified with Podman instead.

## Tests

```bash
cd apps/api && uv run pytest -q
```

Result in this workspace: **29 passed, 1 skipped** (30 collected). The skipped test is the PostgreSQL migration test; run it with an empty
PostgreSQL URL:

```bash
cd apps/api
TEST_DATABASE_URL='postgresql+psycopg://user:***@localhost:5432/formnexa' uv run pytest -q -m postgres
```

Frontend:

```bash
cd apps/web
npm ci
npm run lint
npm run typecheck
npm run build
```

Current result: lint 0, typecheck 0, build 0.

## API

| Method | Path | Description |
| --- | --- | --- |
| GET | `/healthz` | Liveness/health plus database reachability and request id. |
| GET | `/api/models` | List/search models; `q` searches `slug`, `title` and `description`. Query: `q`, `category`, `limit`. Response: `count`, `models`. |

Example:

```bash
curl -fsS 'http://127.0.0.1:8000/api/models?q=rack' | jq
```

## Layout

```text
.
├── apps/
│   ├── api/
│   │   ├── app/
│   │   │   ├── api/            # health, models
│   │   │   ├── core/           # settings, middleware
│   │   │   └── db/             # SQLAlchemy models, Alembic
│   │   ├── tests/              # 5 test files + conftest
│   │   ├── alembic.ini
│   │   └── pyproject.toml
│   └── web/
│       ├── app/page.tsx        # server component + search form
│       ├── app/explore/page.tsx# filtered, dynamic results
│       └── package.json
├── infrastructure/docker/      # Dockerfile, entrypoint, compose
├── docs/
│   ├── AUDIT_FIX_REPORT.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   └── SECURITY.md
├── .github/workflows/ci.yml
├── requirements.lock.txt
└── uv.lock
```

## Documentation

- [`REPORT.md`](REPORT.md) — current verification report and next steps.
- [`docs/AUDIT_FIX_REPORT.md`](docs/AUDIT_FIX_REPORT.md) — technical audit,
  fixes, changed files, test results and residual limitations.
- [`docs/SECURITY.md`](docs/SECURITY.md) — security baseline and
  configuration.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — architecture, runtime,
  CI and known limits.
- [`docs/DATABASE.md`](docs/DATABASE.md) — schema, seed and migration
  notes.

## Note on scope

PHASE 1 (design system) and new product features are intentionally not
implemented here. The user's instruction is to fix the current project on
the basis of the technical audit, not to start the new homepage or new
product functionality. The technical base is finished so that PHASE 1 can
start with verified infrastructure.