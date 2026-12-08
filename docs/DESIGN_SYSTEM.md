# FORMNEXA — Design System

Status: implemented with the first PHASE 1 delivery (2026-12-07). This document describes the system that is actually implemented in `apps/web` (Next.js 16 + TypeScript + Tailwind CSS 4). It is a design and implementation record, not a marketing spec. If something is not implemented, it is not described as available.

## 1. Principles

- **Professional technical software.** FORMNEXA reads as a precise, calm tool for people who work with 3D models: clear hierarchy, dense but generous metadata, no decorative noise.
- **Model library first.** Search, categories and real model data come before generic marketing blocks. The homepage explains the product and gets the user to a useful result quickly.
- **Creative workspace, not a generic SaaS template.** The visual language is a dark "workbench" with a single cool accent, technical mono metadata and strong typographic contrast. It should feel like a model-discovery tool, not an e-commerce catalog or a dashboard.
- **Data honesty.** Every visible count, model, category, author and license comes from the API. No invented numbers, no placeholder content presented as real data. When the API has no data or fails, the UI says so.
- **Composable and reusable.** The design is implemented with the existing Next.js + TypeScript + Tailwind stack. There are no unnecessary UI libraries; components are small, typed and used in more than one place.
- **Accessible by default.** Semantic elements, keyboard focus, visible focus states, reduced-motion support and sufficient contrast are part of the system, not an afterthought.

## 2. Color

The theme is **dark only** for the first delivery. It uses a near-black ink background, layered surfaces, cool borders and a single blue accent. The tokens are defined in `apps/web/app/globals.css` under `@theme`.

| Token | Value | Use |
| --- | --- | --- |
| `bg` | `#080a0d` | Page background, the darkest surface. |
| `surface` | `#0f1318` | Primary panels and cards. |
| `surface-2` | `#151b22` | Secondary panels, inputs, hovered rows. |
| `elevated` | `#1c242d` | Raised surfaces, active/hover states, stronger panels. |
| `border` | `#26303a` | Default 1px borders and separators. |
| `border-strong` | `#3a4855` | Stronger borders, active controls, focus-adjacent edges. |
| `foreground` | `#f2f5f8` | Primary text and icons. |
| `muted` | `#9ba8b5` | Secondary text, lead/body copy. |
| `faint` | `#71808f` | Meta text, slugs, timestamps, disabled-ish secondary labels. |
| `accent` | `#6fb3ff` | Primary interactive accent, links, focus ring, selected states. |
| `accent-strong` | `#93c5ff` | Brighter accent on hover/active and emphasis. |
| `accent-foreground` | `#061018` | Text on the accent fill. |
| `success` | `#62d99a` | Positive/available states. |
| `warning` | `#f2c14e` | Caution/pending states. |
| `danger` | `#ff8b8b` | Errors and destructive/invalid states. |

Rules:

- Accent is used for action and selection, not for large decorative areas. The page stays mostly neutral so model imagery and metadata dominate.
- Surface layers are separated by borders and subtle elevation, not by large color blocks. `surface` is the default card/panel; `surface-2` is a recessed or secondary area; `elevated` is a raised control or active item.
- Text uses `foreground` for primary content, `muted` for supporting content and `faint` for meta content. Do not use `faint` for long-form text.
- Status colors (`success`, `warning`, `danger`) are reserved for status semantics. They are not used as decoration.
- Selection uses the accent background with `accent-foreground` text. The default scrollbar is dark and uses `border`/`border-strong`.

## 3. Typography

The app uses the system font stack only. No external font service or font download is part of the first delivery.

- Sans: `ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`.
- Mono: `ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace`.

Scale and roles:

| Class | Size / weight / line-height | Role |
| --- | --- | --- |
| `text-display` | `clamp(2.75rem, 5.2vw, 4.75rem)`, 650, 1.02, `-0.035em` | Homepage hero statement; balanced wrapping. |
| `text-h1` | `clamp(2rem, 3.4vw, 3.25rem)`, 650, 1.08, `-0.03em` | Page titles. |
| `text-h2` | `clamp(1.5rem, 2.2vw, 2.125rem)`, 600, 1.15, `-0.02em` | Section headings. |
| `text-h3` | `1.125rem`, 600, 1.35, `-0.01em` | Card titles and compact headings. |
| `text-eyebrow` | mono `0.75rem`, 1.4, `0.16em`, uppercase | Labels, category/eyebrow metadata. |
| `text-meta` | mono `0.75rem`, 1.5 | Slugs, counts, technical metadata. |
| `text-lead` | `1.0625rem`, 1.7 | Intro paragraphs under a page/hero title. |
| `text-body` | `0.9375rem`, 1.6 | Body copy in prose sections. |
| `text-small` | `0.875rem`, 1.5 | Secondary metadata and helper text. |

Rules:

- Headings use `text-wrap: balance` to avoid orphaned words; body text uses the default left alignment.
- The mono face is for technical labels and metadata, not for long paragraphs.
- Weights are limited to 400/500/600/650 in practice; the scale has a clear hierarchy without many weights.
- The display size is fluid with `clamp()` so the hero stays strong on mobile and does not overshoot on large screens.

## 4. Spacing, layout and surfaces

Spacing uses the Tailwind 4px base. The common rhythm is `4, 8, 12, 16, 24, 32, 48, 64`; page sections use the larger steps (roughly 64px vertical on mobile and 96px on large screens, with the component paddings/gaps around them). The important rule is consistency: one gap scale inside a group, one section rhythm between groups.

- The root layout is a full-height flex column: `SiteHeader`, a flexible content area and `SiteFooter`. The content area is `flex-1` so the footer stays at the bottom on short pages.
- The pages use the full width with a responsive container/grid; the model grid collapses from one column on narrow screens to multiple columns on larger screens. The exact breakpoints are the Tailwind responsive prefixes used in the page components (`sm`, `lg`, `xl`).
- Surfaces:
  - `.panel` — 1px `border`, `surface`, `radius-lg`. Default card/panel.
  - `.panel-soft` — 1px `border`, a `surface-2 → surface` gradient, `radius-lg`. Recessed/featured areas.
  - `.bg-grid` — a 48px technical grid with a radial mask, used for hero/backdrop texture only. It should stay subtle and must not compete with content.
- Inputs and controls sit on `surface`/`surface-2` with a 1px border; focus uses the accent ring (see §6). Cards do not rely on shadows alone to separate themselves from the page.

## 5. Radii, borders and elevation

| Token | Value | Use |
| --- | --- | --- |
| `radius-sm` | `0.5rem` (8px) | Small controls, chips, compact metadata. |
| `radius-md` | `0.75rem` (12px) | Inputs, small cards, compact controls. |
| `radius-lg` | `1rem` (16px) | Default cards/panels. |
| `radius-xl` | `1.25rem` (20px) | Large featured cards/panels. |

- Borders are 1px by default. `border` is the normal separator; `border-strong` is for active controls, stronger edges and focused-adjacent emphasis.
- Shadows are limited: `sm` for small raised controls, `md` for cards/panels that need separation, `lg` for large overlays/featured surfaces. Shadows are dark and subtle; they do not replace borders or spacing.
- The system avoids large blurred decorations, gradients on text, and multiple accent colors in one view.

## 6. Interaction states and accessibility

- **Focus:** a global `:focus-visible` ring uses a 2px accent outline with a 2px offset. Keyboard users always see the ring; mouse users are not forced into it.
- **Hover:** interactive elements use a subtle surface/border/accent shift. The change is visible but does not move layout.
- **Active/pressed:** controls use a slightly darker/stronger surface or accent; the state is short and clear.
- **Disabled:** disabled controls keep readable text and do not pretend to be actionable; the disabled style is applied consistently.
- **Links:** primary navigation and card links use the accent for the visited/active state and a clear hover; cards are keyboard-accessible through a real link/control, not a clickable `div`.
- **Reduced motion:** `prefers-reduced-motion: reduce` disables smooth scrolling and reduces animation/transition durations to a minimum. The UI remains fully usable.
- **Semantic structure:** the header is a navigation landmark, the footer is a contentinfo landmark, headings follow the page hierarchy, and form fields have labels. The search/filter controls are real form controls/links that update the URL and the results.
- **Responsive:** the navigation has a desktop and a mobile presentation; the model/category grids stack on narrow screens; the header/menu remains usable at 360px width. The pages are tested with the production build, not only in development.

## 7. Components

The system is implemented with these reusable components (all under `apps/web/components`):

| Component | Purpose | Implemented behavior |
| --- | --- | --- |
| `ui/button.tsx` | Base button styling | The implemented button variants/sizes for primary and secondary actions, with focus/hover/active/disabled states. |
| `ui/button-link.tsx` | Button-styled links | Uses the same visual language as `Button` for navigation/CTAs; real `Link` behavior. |
| `ui/badge.tsx` | Small metadata labels | Used for licenses, status-like metadata and compact tags. |
| `ui/icon.tsx` | Inline icons | A small icon set for categories/search/UI affordances; no icon-font service. |
| `search/search-bar.tsx` | Text search field | Controlled search field that submits/normalizes the query; accessible label and clear state. |
| `filters/category-pill.tsx` | Category filter | A real filter control/link that updates the Explore result set; active state is visually distinct. |
| `categories/category-card.tsx` | Category preview | Icon, name and model count from the API; links to the filtered Explore view. |
| `cards/model-card.tsx` | Reusable model presentation | Preview image/placeholder, title, category, author (when available), license (when available), slug/metadata and a link to the model detail/preview surface. Ready for a future 3D preview slot. |
| `layout/site-header.tsx` | Unified navigation | Logo, primary nav (Home, Explore and the planned areas, with the planned ones clearly marked/prepared), desktop and mobile presentations; active route state. |
| `layout/site-footer.tsx` | Site footer | Product/prepared links, metadata and legal/technical information; no fake links. |
| `ui/empty-state.tsx` | Empty data | Title, explanation and an action; used when the API has no results. |
| `ui/error-state.tsx` | API/load failure | Title, explanation and an action (retry/explore); used when the API is unavailable. |
| `layout/language-switcher.tsx` | Locale switch | EN/CS links that keep the current path and query string, with the active locale marked. |

`ModelCard` is the reusable presentation primitive. It shows only fields that the API provides: preview image (or a generated placeholder when there is no thumbnail), title, category, author if present, license if present, and the slug/metadata that is useful for scanning. The card is prepared for a future 3D preview: the preview slot is a separate component (`ModelPreviewImage`/placeholder) so a viewer can be swapped in without changing the card's data or layout contract.

## 8. Homepage

The homepage is a product entry point, not a generic landing page:

1. **Hero:** the FORMNEXA value proposition, a strong search field, a short explanation of what the library is, and a real model preview/featured item from the API. The hero shows the real result count and a path to Explore.
2. **Categories:** a grid of the real categories with counts, linking to the filtered Explore view.
3. **Featured models:** a selection of real models from the API (the first page/featured set), each as a `ModelCard`. If there are no models or the API fails, the page shows the corresponding empty/error state instead of invented content.
4. **Path to Explore:** a clear action to the full discovery page.

The homepage is server-rendered and reads `API_BASE_URL` at request time. It does not use fake statistics, fake model counts or nonexistent features. The current data is the seed catalogue (4 models, 6 categories, 5 authors, 5 licenses); the page adapts when the API has more data.

## 9. Explore

`/explore` is the discovery page and the main product surface:

- **Search:** a text search field that updates the URL/query and calls the API with `q`. The API searches slug/title/description (the actual contract), so the copy and the behavior match.
- **Category filter:** category pills/links that update the query/category and call the API with `category`. The active filter is visible.
- **Results:** the server component reads `q`/`category` from the search params, calls the API, and renders the real results as `ModelCard` items. The count line shows the number of models returned (`Zobrazeno N model…`), and the grid is responsive.
- **States:** a dedicated loading route (`app/explore/loading.tsx`) for the navigation loading state; an empty state when the API returns no models; an error state when the API is unavailable, with an action to retry/return to Explore.
- **URL/shareability:** the query and category live in the URL, so a filtered result can be shared/reloaded. The controls actually change the API results; they are not decorative.
- **Responsive:** one column on narrow screens, multiple columns from the `sm`/`lg`/`xl` breakpoints; the toolbar wraps and remains usable on mobile.

The existing API contract is preserved: `/api/models` with the `q`/`category`/limit parameters, returning the models and the count in the response. The frontend does not fake filters or client-side filtering of a full list.

## 10. Data, loading, empty and error behavior

- All model/category/author/license data comes from the API. The frontend never invents model names, counts, authors or licenses.
- The API response includes the current response count and a total; the UI uses `modelCountLabel()`/`modelRangeLabel()` for correct localized pluralization (`1 model`, `2–4 modely`, `5+ modelů`, `0 modelů`/the empty state). The range is presented from real API values; no counts are invented.
- Loading: the app uses the route-level loading UI and the natural server-request latency. There is no fake skeleton that pretends to be a model grid for a long time.
- Empty: a distinct empty state explains that no models match and offers a path back to the full catalogue/Explore.
- Error: an API failure is shown as an error state with a clear action, not a blank page or a fake success state. The error copy does not print internal URLs.
- The same states exist on the homepage (featured models) and Explore (results), with the appropriate action.

## 11. Responsive behavior

- The header collapses to a mobile navigation presentation; the primary actions remain reachable.
- The hero stacks on narrow screens; the search remains prominent.
- The category grid and the model grid collapse to one column on small screens and expand to the available columns on larger screens.
- Typography is fluid where it needs to be (`clamp()`), but metadata remains readable; the mono meta text does not overflow its container.
- Touch targets are at least the size of the implemented controls; the mobile menu and filter pills are reachable by touch.

## 12. Implementation map

- Design tokens/global styles: `apps/web/app/globals.css`.
- Root layout, fonts, header/footer placement: `apps/web/app/layout.tsx`.
- Homepage: `apps/web/app/page.tsx`.
- Explore: `apps/web/app/explore/page.tsx`; loading UI: `apps/web/app/explore/loading.tsx`.
- Locale catalogs/routing/formatting/metadata: `apps/web/lib/i18n/`; locale header/model guard: `apps/web/proxy.ts`.
- Layout components: `apps/web/components/layout/` (including `language-switcher.tsx`).
- UI components: `apps/web/components/ui/` (`button`, `button-link`, `badge`, `icon`, `empty-state`, `error-state`).
- Model/category/search components: `apps/web/components/cards/`, `categories/`, `filters/`, `search/`.
- API client and helpers: `apps/web/lib/api.ts`, `categories.ts`, `count.ts`, `cx.ts`.
- Build/asset configuration: `apps/web/next.config.ts`.

## 13. Language switching and localization

The interface is English by default and Czech under `/cs`; the language is part of the URL, not a client-only preference. EN keeps `/…` and CS uses `/cs/…`, so a page identity is stable across the switch and the current query (`q`, `category`, `page`) is preserved.

- **Header language switcher:** compact EN/CS links; the active locale is visually and semantically marked. It is a real navigation control, not a form submission.
- **Document language:** the root layout reads the locale header set by `proxy.ts` and emits `<html lang="en">` or `<html lang="cs">`; screen readers and browser settings get the right language without a client toggle.
- **Metadata:** every page has a localized title/description, a canonical URL and `hreflang` alternates for both locales. Model detail pages use the model-specific title, not the generic page title.
- **Copy:** shared dictionaries are keyed and validated to have identical keys in both directions; a missing key throws in development instead of silently showing English or blank text. Only interface copy is translated — model titles, descriptions and other user content stay in their source language.
- **Numbers/dates/pluralization:** `Intl` formats dates, numbers and file sizes in the active locale. Czech counts use the CLDR 1 / 2–4 / 5+ categories; the implementation covers the cases that matter for the library (including 21/31/101-style counts).
- **Content vs UI language:** content translation/import is not implemented. A Czech user still sees English model metadata unless the source data was authored in Czech.

## 14. Deliberately not in this system yet

- A full Three.js/3D viewer. The model card/preview architecture is ready for one, but the viewer itself is a later part of PHASE 1.
- A model detail page with the full viewer, download/import actions and a complete metadata table.
- Light mode. The first delivery is a dark-only technical theme; light mode would be a separate token/theme pass.
- Filters beyond text search and category (for example author, license, price/size), sorting, and total-based pagination/facets. Pagination is implemented; sorting and richer facets are not.
- Any fake statistics, fake models or fake feature claims.