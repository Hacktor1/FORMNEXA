# FORMNEXA — Database Schema (PHASE 0)

## Entities

| Entity | Table | Columns (all) |
|---|---|---|
| **Author** | `authors` | `id`, `display_name`, `profile_image`, `description`, `created_at`, `updated_at` |
| **Category** | `categories` | `id`, `name`, `slug`, `parent_id`, `created_at`, `updated_at` |
| **License** | `licenses` | `id`, `name`, `commercial_use`, `modification_allowed`, `attribution_required`, `source_url` |
| **Model** | `models` | `id`, `slug`, `title`, `description`, `category_id`, `author_id`, `license_id`, `thumbnail`, `preview_file`, `visibility`, `created_at`, `updated_at` |
| **ModelFile** | `model_files` | `id`, `model_id`, `filename`, `format`, `size`, `storage_path`, `checksum`, `created_at` |
| **Collection** | `collections` | `id`, `title`, `description`, `thumbnail`, `created_at`, `updated_at` |
| **CollectionModel** | `collection_models` | `collection_id`, `model_id`, `position` |

## Relationships

- **Author — Model**: one-to-many (`models.author_id` → `authors.id`)
- **Category — Model**: one-to-many (`models.category_id` → `categories.id`)
- **License — Model**: one-to-many (`models.license_id` → `licenses.id`)
- **Model — ModelFile**: one-to-many (`model_files.model_id` → `models.id`, `ON DELETE CASCADE`)
- **Collection — Model**: many-to-many (`collection_models` join table)
- **Category — Category**: self-referential (`parent_id` → `categories.id`)

## Constraints

- `models.slug` unique
- All FKs enforced (SQLite case for local dev; Postgres case for Docker)
- Default visibility: `public`

## Indexes

| Table | Columns |
|---|---|
| `authors` | `display_name` |
| `categories` | `id`, `name`, `slug` |
| `licenses` | `id` |
| `models` | `id`, `slug`, `title`, `visibility` |
| `model_files` | `id`, `model_id`, `checksum`, `format` |
| `collections` | `id`, `title` |
| `collection_models` | `collection_id`, `model_id` |

## Migration

`app/db/alembic/versions/0001_init.py` — auto-generated, no down_revision.
Run with:

```bash
# local dev (SQLite)
cd apps/api
DATABASE_URL=sqlite:///formnexa-dev.db .venv/bin/alembic upgrade head

# Docker Postgres (PHASE 3+)
DATABASE_URL=postgresql+psycopg://formnexa:change-me@postgres:5432/formnexa \
  alembic upgrade head
```
