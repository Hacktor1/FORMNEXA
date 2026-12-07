# FORMNEXA — Product Vision

**3D Model Discovery & Creator Platform**

FORMNEXA is a community platform for 3D models and projects. The long-term goal
is not a static catalogue: it is a place where creators can publish, manage and
share their own 3D work, and where everyone can discover, preview and use it. The
product is engineered to become the integration point between a model library, a
built-in 3D editor, AI-assisted modelling, automated 3D printing and other
production technologies.

## Core principle

> **Quality over quantity of features.**

Every phase is small, verifiable and documented. Features are built as extension
points, never bolted on.

## Product vision (long term)

- **Community platform:** creators create accounts, build a creator profile,
  upload 3D models or projects and publish them into a public library.
- **Creator workflow:** name, description, category, tags and license; images
  and 3D files; save as a draft; publish; later edit or remove; view own
  published and draft projects.
- **Discovery:** search, categories, filters, pagination, model detail and a
  browser-based 3D preview.
- **Production:** printing/slicing pipeline, manufacturing network, AI design
  assistant and CAD/editor in later phases.

## What is implemented now (verified)

- **PHASE 0 — foundation:** FastAPI API + Next.js App Router front end,
  PostgreSQL/SQLite, Alembic migrations, seed data, production configuration
  guard.
- **PHASE 1 — library:** design system, homepage, Explore with search/category
  filters, reusable model cards.
- **PHASE 1.2 — model detail and browsing:** a real `/models/[slug]` detail page
  (title, description, category, author, license terms, files/formats, metadata,
  back navigation), an API detail endpoint with 404 handling, a prepared 3D
  preview slot for GLB/GLTF (lazy, no fake assets while no files exist),
  server-side pagination with `total` and preserved `q`/`category` filters,
  404/error/empty states, and the product/architecture/database docs plus this
  roadmap.

## What is planned (not implemented yet)

- **Accounts and authentication:** registration, login/logout, secure password
  storage, session/token expiry, secure cookies, protected endpoints, user
  profile and a link between the account and the author/creator.
- **Community publishing:** create/edit/delete own models and projects, drafts
  vs published content, uploads (images/previews and 3D files), supported
  formats, licenses, size/type limits, authorization, safe storage outside
  public server paths.
- **Creator Studio UI** and import flows; real 3D file serving and preview
  (the current seed contains no files, so the preview is a prepared slot only).
- **Later:** AI design assistant, CAD editor, slicing/print pipeline, printer
  connection, manufacturing network, payments/orders, i18n beyond Czech.

## Design direction

- **Color:** Dark Industrial — deep blacks with a bright blue accent
- **Typography:** system UI sans/mono stack (no external fonts)
- **Layout:** generous whitespace, clear typographic hierarchy
- **Motion:** subtle, fast, performance-first; no heavy effects
- **Principles:** clean, consistent, responsive, accessible

## Language

Czech is the default language of the user interface and all current UI copy.
Internal code/API names stay English. The architecture should allow adding
English and other languages later; a full i18n layer is not implemented yet.