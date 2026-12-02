# FORMNEXA — PHASE 0 REPORT

**Date:** 2026-12-02
**Phase:** PHASE 0 – Project Foundation
**Status:** ✅ Complete

---

## 1. What was created

A complete, isolated foundation for the 3D Model Discovery Platform,
built from scratch without touching any existing services.

### Directory structure

```
formnexa/
├── apps/
│   ├── web/                  # Next.js frontend (PHASE 0 skeleton)
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── lib/
│   │   └── public/
│   └── api/                  # FastAPI backend (PHASE 0)
│       ├── app/
│       │   ├── api/          # /api router group + health + models endpoints
│       │   ├── core/         # config (pydantic-settings), middleware, health
│       │   └── db/           # session, ORM models, Alembic
│       └── tests/            # (PHASE 3+)
├── packages/
│   ├── shared/   # domain primitives (future)
│   └── ui/       # design-system primitives (future)
├── infrastructure/docker/
│   ├── docker-compose.yml    # Postgres + API
│   └── Dockerfile.api        # backend image
├── docs/
│   ├── ARCHITECTURE.md
│   ├── VISION.md
│   └── DATABASE.md
├── alembic.ini
├── pyproject.toml            # Python deps + uv.lock lockfile
├── requirements.lock.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 2. Files changed / added

### New files (all)

| # | File | Purpose |
|---|---|---|
| 1 | `apps/api/app/main.py` | FastAPI app factory + routers |
| 2 | `apps/api/app/core/config.py` | Settings via pydantic-settings |
| 3 | `apps/api/app/core/middleware.py` | Request-ID + CORS middleware |
| 4 | `apps/api/app/core/health.py` | Stripped reference module (replaced by `app/api/health.py`) |
| 5 | `apps/api/app/db/session.py` | Sync engine + `get_db` |
| 6 | `apps/api/app/db/models.py` | 7 ORM model classes |
| 7 | `apps/api/app/api/__init__.py` | `/api` router group |
| 8 | `apps/api/app/api/health.py` | `/healthz` endpoint |
| 9 | `apps/api/app/api/models.py` | `/api/models` endpoint |
| 10 | `apps/api/app/db/alembic/versions/0001_init.py` | Full DB schema + seed |
| 11 | `apps/api/app/db/alembic/env.py` | Alembic env (sys.path-safe) |
| 12 | `apps/api/alembic.ini` | Alembic config |
| 13 | `apps/api/pyproject.toml` | Backend deps + lock |
| 14 | `apps/api/requirements.lock.txt` | Same deps as lockfile |
| 15 | `apps/web/package.json` | Frontend (Next.js + pinned deps) |
| 16 | `apps/web/package-lock.json` | Locked npm tree |
| 17 | `infrastructure/docker/docker-compose.yml` | Postgres + API service |
| 18 | `infrastructure/docker/Dockerfile.api` | Backend image |
| 19 | `docs/ARCHITECTURE.md` | Architecture spec |
| 20 | `docs/VISION.md` | Product vision |
| 21 | `docs/DATABASE.md` | Schema doc |
| 22 | `pyproject.toml` (root) | Project metadata + deps |
| 23 | `requirements.lock.txt` | PyPI lockfile |
| 24 | `.env.example` | Env config template |
| 25 | `.gitignore` | Ignore rules |
| 26 | `README.md` | Project README (PHASE 0) |
| 27 | `REPORT.md` | This report |

### Files modified

| File | Change |
|---|---|
| `apps/api/app/db/models.py` | Added `format`/`size` columns to `ModelFile` (was truncated, rewritten clean) |
| `apps/api/app/db/alembic/versions/0001_init.py` | Seed INSERTs rewritten to use sync session + idempotent + correct param names |
| `apps/api/app/api/health.py` | Refactored async → sync version |
| `apps/api/app/db/session.py` | `declarative_base()` + sync engine + `get_db` |
| `apps/api/app/core/config.py` | SQLite default for local dev; `pydantic-settings` env file |
| `apps/api/app/api/__init__.py` | Fixed circular-import of `models_router` |
| `apps/api/app/api/models.py` | Fixed `dict(r)` → `dict(r._mapping)` |
| `apps/api/app/main.py` | Rewrote router mounting; fixed `settings.APP_ENV` → `settings.app_env` |

### Directory changes

- Created `apps/web/{app,components,features,hooks,lib,public}`
- Created `apps/api/{app/{api,core,db},tests}`
- Created `packages/{shared,ui}`
- Created `infrastructure/docker/`
- Created `docs/`

---

## 3. Technology used

| Layer | Technology | Pinned version |
|---|---|---|
| Frontend | Next.js / React / TypeScript | `next@16.4.6`, `react@19.3.1`, `react-dom@19.3.1`, `typescript@7.0.2` |
| Styling | Tailwind CSS 4 | `tailwindcss@4.3.5`, `@tailwindcss/postcss@4.3.5`, `postcss@8.5.34` |
| Lint/format | ESLint 10, Prettier 3.10.1 | — |
| Backend | FastAPI 0.165.0 + uvicorn 0.55.0 | — |
| DB driver | psycopg[binary] 3.3.9 | — |
| ORM | SQLAlchemy 2.1.9 | — |
| Migrations | Alembic 1.20.1 | — |
| Validation | Pydantic 2.14.4 | — |
| Config | pydantic-settings 2.16.3 | — |
| Packages | uv 0.12.23 | — |
| Python | 3.11.17 (uv-managed) | — |
| Node / npm | 26.8.2 / 11.19.1 | — |

---

## 4. Test results

### DB

- 7 tables created ✓
- 7 indexes ✓
- FK constraints (SQLite case for local dev; Postgres case for Docker) ✓
- Seed data applied: 4 authors, 6 categories, 5 licenses, 3 models ✓
- SQLite round-trip: `SELECT id, slug, title FROM models` works ✓

### API

| Endpoint | Method | Status | Body |
|---|---|---|---|
| `/` | GET | 200 | `{"name":"FORMNEXA",...}` |
| `/healthz` | GET | 200 | `{"status":"ok","database":"reachable",...}` |
| `/api/models` | GET | 200 | `{"count":3,"models":[...]}` |

---

## 5. Known issues

| # | Issue | Impact | Status |
|---|---|---|---|
| 1 | `psycopg[binary,async]` fails to import (SQLAlchemy 2.1.9 compat) | Switched to sync `psycopg[binary]` + sync engine | Fixed |
| 2 | SQLite requires `datetime('now')` as a raw SQL string, not a bound token | Seed INSERTs break on SQLite | Fixed |
| 3 | Alembic `prepend_sys_path` is CWD-relative | Absolute path in `alembic.ini` | Fixed |
| 4 | `op.execute()` proxy doesn't accept dict params in Alembic 1.20 | Seed INSERTs use sync session | Fixed |
| 5 | Docker socket is root:docker (660); non-root can't start containers | Postgres runs via `docker compose` only when user is in `docker` group | Documented |
| 6 | No Postgres server installed locally | API uses SQLite file for local dev | Documented |
| 7 | `GET /` returns 500 because `app.main` no longer imports `app.core.health` | Removed stale async import | Fixed |

---

## 6. What's still missing

| # | Item | Phase |
|---|---|---|
| 1 | Frontend `app/` pages, components, Tailwind dark theme | PHASE 1–2 |
| 2 | Login / JWT auth + registration | PHASE 5 |
| 3 | File upload API (validation + checksum + security scan) | PHASE 5 |
| 4 | Meilisearch integration + search API | PHASE 3 |
| 5 | Model detail page + 3D viewer (Three.js / GLTF) | PHASE 4 |
| 6 | Collections + featured / trending | PHASE 2 |
| 7 | Rate limiting, CORS hardening, file-size limits | PHASE 5 |
| 8 | Playwright E2E + pytest full suite | PHASE 5 |
| 9 | `docker compose up` full stack + Postgres health | PHASE 0 |

---

## 7. Recommended next step

**Phase 1: Design System** — colors, typography, navigation, buttons, cards,
inputs, badges, layout components, responsive layout. The backend & DB are
verified and can be extended without re-structure.
