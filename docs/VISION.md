# FORMNEXA — Product Vision

**Status:** long-term product vision, with the current implementation called out separately.
**Current build:** a read-only 3D model library with a design system, search/filter/pagination, model detail pages and a prepared 3D preview slot. Accounts, uploads, publishing, creator profiles, PCB/firmware support, AI, marketplace and manufacturing are **not implemented**.
**Scope of this document:** product vision and architectural direction. It does not authorize or describe new code.

---

## 1. The product in one sentence

FORMNEXA is a global ecosystem for people who build things: a place to discover, create, share, learn from and eventually manufacture complete technical projects — where **one project can contain everything needed to understand, build, remix or produce it**, from a single 3D-printed part to a connected electronic and mechanical product.

**One Project. Everything Connected.**

3D printing is the entry point and one of the most visible expression formats, not the whole product. A printed bracket, a sensor node, a robotic arm and a complete workshop system are all projects. The difference is scope, not kind.

FORMNEXA must not become another Printables/Thingiverse clone, or a generic file host. It is an ecosystem: discover, create, share, learn from, remix and eventually manufacture complete technical projects. The platform should feel like a workshop and a library at the same time — useful to a person who needs one printed part, and deep enough for a maker publishing a full electronic product.

---

## 2. Who FORMNEXA is for

- **DIY creators and hobbyists** who want to print, build, modify or fix something and share what they learned.
- **Makers and tinkerers** who work across 3D printing, electronics, code and mechanical design.
- **Engineers and electronics enthusiasts** who need more than a model: schematics, firmware, components, datasheets and build instructions.
- **Educators and learners** who need structured tutorials, practical projects and clear safety/tooling information.
- **Advanced creators** who publish complete projects with many connected assets and want their work to be discoverable, reusable and attributable.
- **Future buyers and manufacturers** who may eventually order physical parts or a complete build through a separate production path.

The product must serve the first user and the advanced user without forcing either to understand the other's workflow. A beginner should see a simple, welcoming catalog. An advanced creator should be able to expose the complexity only where it matters.

---

## 3. The project is the unit of the product

A **Project** is the central entity. It is not an STL file, a model card or a database row called “model”. It is the thing a creator publishes and a learner, buyer or remixer interacts with.

A project can be:

- **Minimal:** one 3D model, one creator, one license, one category.
- **Complete:** a 3D enclosure, a PCB, firmware, a bill of materials, datasheets, an assembly guide, images/video and, eventually, a production specification.
- **Collaborative:** created by one creator or contributed to by others.
- **Versioned:** released versions with change history, so a build guide, firmware or manufacturing file can be tied to the exact revision it describes.
- **Optional in its parts:** no section is required unless the project genuinely needs it. A simple printed part must not need a PCB, firmware or BOM to exist.

The important design rule is **progressive disclosure**: the platform reveals advanced options when they are relevant, not all at once. A beginner publishing a keychain should not be asked to fill in a stack trace of electronics fields. An advanced creator should be able to add a PCB, firmware and a BOM without changing the mental model of “this is my project”.

### 3.1 What “connected” means

Connection is not a free-text note. It is an explicit, version-aware relationship between assets:

- an enclosure is linked to the PCB/mechanical interface it fits;
- firmware is linked to a particular hardware/PCB revision;
- a BOM is linked to the PCB revision and component versions it describes;
- a datasheet is linked to the component it describes;
- a build guide is linked to the project version it applies to;
- a production specification is linked to the version and process it describes.

A viewer should be able to move from a project to its parts, from a part to its datasheet, from a BOM to a component, and from a guide to the exact build it describes. If a relationship cannot be expressed, it is probably a note, not a connection.

---

## 4. What can live inside a project

A project may contain none, some or all of the following. None of these sections is required by the platform; the project is valid with a single 3D asset.

| Area | Examples | Why it matters |
|---|---|---|
| 3D models and CAD | STL, 3MF, STEP, GLB/GLTF, printable or mechanical designs | The entry point; enables printing, inspection and mechanical reuse. |
| PCB and electronics | Schematic, layout, Gerbers/ODB++, board 3D data, panelization | Turns a model into an electronic product or a more complete build. |
| Firmware and source code | Source, build configuration, target, firmware binary, tests, notes | Connects software to a particular hardware revision. |
| Components | Manufacturers, part numbers, datasheets, lifecycle status, substitutes | Makes a BOM and a build understandable and reproducible. |
| Documentation | Datasheets, manuals, requirements, interfaces, safety notes | Gives context and reduces guesswork. |
| Build guides | Step-by-step instructions, tools, time, skill level, safety, media | Turns files into a build someone can actually follow. |
| Media | Images, renders, diagrams, video, 3D previews | Communicates intent and result; supports discovery and learning. |
| Production | Materials, quantities, tolerances, finishes, process, compliance (future) | Connects a digital project to physical production, if it ever happens. |
| Licensing and rights | Project/asset licenses, attribution, commercial-use and modification terms | Makes sharing, remixing and eventual commerce explicit. |

A project can be a single 3D model with a cover image and a license. It can also be a full system. The platform should not decide which kind of project is “real”.

---

## 5. Main product areas

### Explore — the discovery center

Explore is where people find work. It should surface complete projects, 3D models, PCB designs, electronics, firmware, components, tutorials and technical resources — not expose every technical category as a separate top-level navigation item.

Users need categories, filters, search, tags and recommendations. Discovery should work for both “I want a bracket” and “I want a complete smart-lock build”. Search should be honest about what it covers; recommendations should be explainable and not fake engagement.

**Current state:** `/explore` provides server-side search over slug/title/description, a category filter, pagination and a grid of 4 seed models. There are no accounts, recommendations, component/firmware facets or project pages yet.

### Community — people and collaboration

Community is the social and collaborative layer: creator profiles, following, comments and discussions, questions and answers, project feedback, collections and bookmarks, remixes and derivative projects, and community contributions.

Remixing is especially important for a DIY ecosystem: a derivative should be clearly connected to its parent, preserve attribution and respect license compatibility. Community features need moderation, reporting and trust/safety from the beginning, not as an afterthought.

**Current state:** none. The `collections` tables exist in the schema, but they are empty, have no owner/visibility model and have no API or UI. Accounts and profiles are not implemented.

### Learn — education

Learn is a dedicated educational area: tutorials, step-by-step guides, electronics education, 3D modeling education, PCB design guides, firmware tutorials and practical DIY projects. Community knowledge sharing belongs here too.

Learn content should connect to real projects and assets wherever possible: a guide about a smart lock should link to the same PCB, firmware, enclosure and BOM the reader needs. Education is not a separate content silo; it is another way to use a project.

**Current state:** none as a dedicated area. Build guides and tutorials are future content/entities.

### Create — a unified creation entry point

Create is the single entry point for making something: uploading a 3D model, creating a complete project, creating a PCB project, publishing firmware, adding components and documentation, and — in the future — using built-in editors.

The interface should reveal advanced options progressively. A first-time user should be able to publish a simple 3D model in a few steps. An advanced creator should be able to add assets, versions, components, guides and production metadata without leaving the project. Future built-in editors are independent modules, not a single monolithic “create” application.

**Current state:** no create UI, uploads or publishing. The API is read-only.

### My Workspace — a personal creator workspace

My Workspace is where a creator manages drafts, published projects, uploaded assets, versions, analytics, project management and collaboration. It should be a workspace, not a second public catalog: private by default where appropriate, with clear states for draft, in review, published, archived and rejected.

**Current state:** none.

---

## 6. How the areas form a loop

```text
Create / Studio / uploads
        │
        ▼
Publish (draft → review → public)
        │
        ├──► Explore: discovery, search, filters, recommendations
        ├──► Community: profiles, comments, Q&A, feedback, remixes
        └──► Learn: tutorials, guides, practical projects
                    │
                    ▼
            Remix / improve / rebuild
                    │
                    ▼
        Production spec → Manufacturing Network (optional, long-term)
```

Manufacturing is an outcome, not the library. It should stay a separate direction so the core discovery, creation, learning and community experience does not depend on factories, printers or CNC machines. A project can be complete and useful forever without ever being manufactured.

---

## 7. Current product vs long-term ambition

This is the honesty boundary. If something is not in the “Implemented now” column, it is not built.

| Area | Implemented now | Planned next | Long-term vision |
|---|---|---|---|
| Catalog | 4 seed models; read-only `GET /api/models` and `GET /api/models/{slug}`; `/explore` with search/category/pagination; detail pages | Accounts, uploads, publishing, drafts, own workspace, real file serving | A global, multilingual project ecosystem with recommendations and complete project pages |
| 3D | Design system; model cards; detail page; `@google/model-viewer` slot; no real files (`preview3d.url` is `null`) | Upload/serve 3D files; working previews; more formats | Browser-based 3D Studio; AI-assisted design; advanced CAM/export paths |
| Community | None; `collections` schema-only and empty | Profiles, following, comments/Q&A, collections/bookmarks, remixes, moderation | A global, moderated community that collaborates and attributes derivatives |
| Learn | None as a dedicated area | Tutorials, guides, practical projects linked to projects | Structured education across 3D, electronics, PCB and firmware |
| PCB/firmware | None | Project assets for PCB, firmware, components, BOM, datasheets, guides; import/integration | PCB Studio and an AI assistant that work across asset types |
| Marketplace | None | Digital product sales, licensing, payments, payouts, bundles | Bundles, physical products and manufacturing services later |
| Manufacturing | None | Production specifications and partner/quote concepts (far future) | A manufacturing network with quotes, fulfillment and quality |
| Language | Czech UI copy; English seed metadata; hard-coded `cs-CZ` date formatting; no i18n layer | English default + Czech, proper i18n architecture, more languages over time | Global platform with localized UI, content and commerce |

---

## 8. Design and UX philosophy

FORMNEXA must retain its own visual identity. The current dark technical direction is a foundation, not a constraint. It should be developed into a distinctive, premium and modern experience — not copied from Printables, Thingiverse, GitHub or Tinkercad.

Long-term design goals:

- **Distinctive identity:** dark, technical, precise, with a confident visual voice.
- **Progressive disclosure:** a beginner sees a simple, welcoming product; advanced capabilities appear when needed.
- **Rich but controlled depth:** good 3D previews, diagrams and detail, without visual clutter.
- **High-quality typography and information hierarchy:** scan the important thing first.
- **Motion with purpose:** smooth transitions that improve orientation, not decoration for its own sake. Motion must respect reduced-motion preferences and performance budgets.
- **Responsive desktop and mobile:** the same information hierarchy, adapted layout.
- **Excellent 3D and media:** real previews, meaningful states, clear errors, no fake assets.
- **Accessibility:** keyboard access, focus states, contrast, labels, captions where relevant, and WCAG-oriented usability from the start.
- **Create feels like a workshop, not a form:** guided, contextual, forgiving, with clear progress and recovery.

The most important UX rule is progressive disclosure. The second is clarity: a user should always know where they are, what they can do next, and what will happen when they publish or share something.

---

## 9. Global platform and language

FORMNEXA is intended for a worldwide audience. English is the default interface language; Czech is an additional supported language; more languages can follow.

This requires a proper localization architecture from the beginning, not manual replacement of Czech strings:

- locale-aware URLs (for example `/en/...` and `/cs/...`) so links and shared URLs are unambiguous;
- message catalogs for interface text, with pluralization and formatting handled by the framework/`Intl`;
- localized dates, times, time zones, numbers and currency;
- `<html lang>`, language switcher, SEO metadata and `hreflang`;
- RTL support planned for future languages;
- content language treated separately from UI language: a project may be authored in one language and read by users in another;
- a translation workflow (human review, terminology, fallback) rather than automatic guessing for public-facing copy;
- currency and tax planning for the future marketplace, using ISO 4217 currencies and minor units.

**Current state:** the UI is Czech-only; seed metadata is English; date formatting is hard-coded to `cs-CZ`; a pluralization helper exists; there is no i18n routing, catalog or locale switching. This is a known gap, not an implemented capability. The architecture must introduce i18n before more UI copy is added, not after.

---

## 10. Engineering and product principles

1. **Project-first.** The project is the aggregate/root; assets, versions, components and guides hang off it. A file is not the product.
2. **Optional capabilities.** A simple project must not require the full stack. Sections are capabilities, not mandatory fields.
3. **Versioned thinking.** Releases are snapshots; relationships are version-aware; change history is part of the product.
4. **Extensible without premature complexity.** Use typed asset types and explicit relationships; add capabilities when a real use case needs them. Do not build microservices, an event sourcing system or a general-purpose platform on day one.
5. **Modular monolith.** Start with a clear module boundary in one deployable application. Split into services only when a real scaling, isolation or team reason exists.
6. **Security and privacy by default.** Authentication, authorization, upload validation, safe storage, rate limiting and data deletion are part of the design, not a later cleanup.
7. **Licensing and attribution first-class.** Remixing, resale and commercial use depend on clear rights. The data model should support them from the beginning.
8. **Accessibility and performance are product requirements.** A beautiful site that cannot be used or that collapses on a laptop is not premium.
9. **Documentation matches code.** “Implemented”, “planned” and “vision” must be visually and explicitly separate. Invented functionality is worse than a missing feature.
10. **Simplest vertical slice.** Prove the creation → publication → discovery loop end to end before adding breadth.

---

## 11. What success looks like (vision, not a commitment)

- A beginner can find a simple printed part, understand what it is, use it and know what they need next.
- An advanced maker can publish a complete project with a PCB, firmware, enclosure, BOM and guide, with everything connected to the same version.
- A learner can follow a guide that points to real assets and a build that makes sense.
- A community can discuss, ask, remix and attribute derivative work.
- Eventually, a project can be manufactured through a separate network, without turning the library into a factory control system.
- A creator can start with a single model and grow into a complete product without migrating to another platform or losing the meaning of their work.

These are outcomes, not a dated promise. The roadmap is directional; the product earns each stage with a working, verified slice.

---

## 12. Guardrails and non-goals

- Not a clone of an existing model library, and not a generic file host.
- Not a marketplace or payment system now.
- Not a manufacturing integration, printer manager or CNC controller now.
- Not a full CAD/EDA suite now; those are later, independent products/modules.
- Not an AI feature now; AI is a future assistant with human review, not an autonomous publisher.
- Not auth, uploads, profiles, Creator Studio, PCB tools, the 3D editor, AI, marketplace or manufacturing in this documentation phase.
- No requirement that a simple model carry the complexity of a complete product.
- No premature microservices or a database schema built for every future feature at once.