# FORMNEXA

**3D Model Discovery Platform — PHASE 0 foundation.**

A professional, modern, extensible web platform for discovering, searching,
and previewing 3D models. It is not a simple STL catalogue — it is designed to
become the integration point between 3D model libraries, a built-in 3D editor,
AI-assisted modelling, and automated 3D printing.

## 🚀 Quick start (local dev)

```bash
# 1. Backend
cd apps/api
uv sync
uv run alembic upgrade head            # apply DB schema
uv run .venv/bin/uvicorn app.main:app --reload --port 8000

# 2. Frontend
cd ../web
npm install
npm run dev                            # http://localhost:3000
```

The `/healthz` endpoint confirms the API is alive and the DB is reachable:
`curl http://localhost:8000/healthz`

## 📖 Documentation

| File | Description |
|---|---|
| `docs/VISION.md` | Product vision & roadmap |
| `docs/ARCHITECTURE.md` | Architecture & layered design |
| `docs/DATABASE.md` | DB schema & relationships |

## Tech stack

- **Frontend:** Next.js 16 · React 19 · TypeScript · Tailwind CSS 4
- **Backend:** FastAPI 0.165 · SQLAlchemy 2 · Alembic 1.20 · Pydantic 2
- **Search:** PostgreSQL → Meilisearch (PHASE 3+)
- **Docker:** `docker compose up` (Postgres + API)

## Project phases

| Phase | Description |
|---|---|
| PHASE 0 | Project Foundation (current) |
| PHASE 1 | Design System |
| PHASE 2 | Homepage |
| PHASE 3 | Model Library + Search |
| PHASE 4 | 3D Preview |
| PHASE 5 | Stabilization / MVP |

## Security & safety

- Validation of all inputs, CORS-strict, request-ID middleware
- No secrets committed; `.env.example` only
- Model files treated as untrusted input; storage paths not exposed via API

## License

Proprietary — Formnex Labs. (See `LICENSE`.)
