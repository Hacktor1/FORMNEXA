import Link from "next/link";
import { CategoryPill } from "../../components/filters/category-pill";
import { ModelCard } from "../../components/cards/model-card";
import { ProjectCard } from "../../components/projects/project-card";
import { SearchBar } from "../../components/search/search-bar";
import { EmptyState } from "../../components/ui/empty-state";
import { ErrorState } from "../../components/ui/error-state";
import { ButtonLink } from "../../components/ui/button-link";
import { Icon } from "../../components/ui/icon";
import { Pagination } from "../../components/pagination/pagination";
import {
  fetchModels,
  type ModelsResponse,
  type ProjectListResponse,
} from "../../lib/api";
import { fetchPublicProjects } from "../../lib/server-api";
import { CATEGORIES, categoryLabel } from "../../lib/categories";
import {
  buildExploreHref,
  type ExploreContentType,
  type ExploreView,
} from "../../lib/explore-href";
import {
  modelCountLabel,
  modelRangeLabel,
  projectCountLabel,
} from "../../lib/count";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

export type SearchParams = Promise<{
  q?: string | string[];
  category?: string | string[];
  page?: string | string[];
  view?: string | string[];
  content_type?: string | string[];
}>;

function firstParam(value: string | string[] | undefined): string | undefined {
  if (Array.isArray(value)) {
    return value[0];
  }
  return value;
}

function parsePage(value: string | string[] | undefined): number {
  const parsed = Number.parseInt(firstParam(value) ?? "1", 10);
  return Number.isFinite(parsed) && parsed >= 1 ? parsed : 1;
}

function parseContentType(
  value: string | string[] | undefined,
): ExploreContentType | undefined {
  const candidate = firstParam(value);
  return candidate === "3d_model" ||
    candidate === "image" ||
    candidate === "mixed" ||
    candidate === "none"
    ? candidate
    : undefined;
}

const CONTENT_TYPES: Array<{
  value: ExploreContentType | null;
  labelKey: "explore.all" | "projects.contentType3d" | "projects.contentTypeImage" | "projects.contentTypeMixed" | "projects.contentTypeNone";
}> = [
  { value: null, labelKey: "explore.all" },
  { value: "3d_model", labelKey: "projects.contentType3d" },
  { value: "image", labelKey: "projects.contentTypeImage" },
  { value: "mixed", labelKey: "projects.contentTypeMixed" },
  { value: "none", labelKey: "projects.contentTypeNone" },
];

const PAGE_SIZE = 12;

export async function ExplorePage({
  locale,
  searchParams,
}: {
  locale: Locale;
  searchParams: SearchParams;
}) {
  const t = getT(locale);
  const params = await searchParams;
  const q = (firstParam(params.q) ?? "").trim();
  const category = (firstParam(params.category) ?? "").trim();
  const page = parsePage(firstParam(params.page));
  const view: ExploreView = firstParam(params.view) === "projects" ? "projects" : "models";
  const contentType = parseContentType(firstParam(params.content_type));
  const offset = (page - 1) * PAGE_SIZE;
  const isProjects = view === "projects";

  let data: ModelsResponse | Awaited<ReturnType<typeof fetchPublicProjects>> | null =
    null;
  let hasError = false;

  try {
    data = isProjects
      ? await fetchPublicProjects({
          query: q || undefined,
          contentType,
          sort: "created",
          limit: PAGE_SIZE,
          offset,
        })
      : await fetchModels(q || undefined, category || undefined, PAGE_SIZE, offset);
  } catch {
    hasError = true;
  }

  const modelsHref = buildExploreHref({
    q: q || undefined,
    category: isProjects ? undefined : category || undefined,
    locale,
  });
  const projectsHref = buildExploreHref({
    q: q || undefined,
    view: "projects",
    locale,
  });
  const libraryHref = localizedPath("/explore", locale);
  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.limit)) : 1;
  const projectData =
    data && isProjects ? (data as ProjectListResponse) : null;
  const modelData = data && !isProjects ? (data as ModelsResponse) : null;
  const pageOutOfBounds = Boolean(data && data.total > 0 && page > totalPages);
  const lastPageHref = buildExploreHref({
    q: q || undefined,
    category: isProjects ? undefined : category || undefined,
    page: totalPages,
    locale,
    view: isProjects ? "projects" : undefined,
    content_type: isProjects ? contentType : undefined,
  });

  return (
    <main className="mx-auto w-full max-w-7xl px-4 pb-16 pt-8 sm:px-6 sm:pt-12 lg:px-8">
      <header className="flex flex-col gap-4 border-b border-border pb-6 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-eyebrow">{t("explore.eyebrow")}</p>
          <h1 className="text-h1 mt-2">
            {isProjects ? t("explore.projectsTitle") : t("explore.title")}
          </h1>
          <p className="text-small mt-2 max-w-2xl text-muted">
            {isProjects ? t("explore.projectsSubtitle") : t("explore.subtitle")}
          </p>
          <Link
            href={isProjects ? modelsHref : projectsHref}
            className="mt-3 inline-flex items-center gap-2 text-sm font-medium text-accent-strong hover:underline"
          >
            <Icon name="folder" className="h-4 w-4" />
            {isProjects ? t("explore.browseModels") : t("explore.browseProjects")}
          </Link>
        </div>
        <p className="text-meta text-muted">
          {hasError
            ? t("explore.unavailable")
            : data
              ? `${t("home.showing")} ${
                  isProjects
                    ? data.total > 0
                      ? t("projects.pageInfo", {
                          start: String(data.offset + 1),
                          end: String(
                            Math.min(data.offset + data.limit, data.total),
                          ),
                          total: String(data.total),
                        })
                      : projectCountLabel(data.total, locale)
                    : modelRangeLabel(
                        data.offset,
                        data.limit,
                        data.total,
                        locale,
                      )
                }`
              : ""}
        </p>
      </header>

      <nav
        aria-label={t("explore.views")}
        className="mt-5 flex flex-wrap gap-2 border-b border-border pb-3"
      >
        <Link
          href={modelsHref}
          aria-current={!isProjects ? "page" : undefined}
          className={
            !isProjects
              ? "inline-flex h-9 items-center rounded-md bg-accent/10 px-3 text-sm font-medium text-accent-strong"
              : "inline-flex h-9 items-center rounded-md px-3 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
          }
        >
          {t("explore.viewModels")}
        </Link>
        <Link
          href={projectsHref}
          aria-current={isProjects ? "page" : undefined}
          className={
            isProjects
              ? "inline-flex h-9 items-center rounded-md bg-accent/10 px-3 text-sm font-medium text-accent-strong"
              : "inline-flex h-9 items-center rounded-md px-3 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
          }
        >
          {t("explore.viewProjects")}
        </Link>
      </nav>

      <div className="mt-6 flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div className="w-full lg:max-w-xl">
          <SearchBar
            action={libraryHref}
            defaultValue={q}
            name="q"
            placeholder={t(
              isProjects
                ? "explore.projectsSearchPlaceholder"
                : "explore.searchPlaceholder",
            )}
            label={t(
              isProjects ? "explore.projectsSearchLabel" : "explore.searchLabel",
            )}
            locale={locale}
            hiddenFields={
              isProjects
                ? {
                    view: "projects",
                    ...(contentType ? { content_type: contentType } : {}),
                  }
                : category
                  ? { category }
                  : {}
            }
          />
        </div>
        <div className="flex flex-wrap gap-2">
          {isProjects ? (
            <>
              {CONTENT_TYPES.map((item) => (
                <CategoryPill
                  key={item.value ?? "all"}
                  label={t(item.labelKey)}
                  href={buildExploreHref({
                    q: q || undefined,
                    view: "projects",
                    content_type: item.value ?? undefined,
                    locale,
                  })}
                  active={contentType === item.value}
                >
                  {t(item.labelKey)}
                </CategoryPill>
              ))}
            </>
          ) : (
            <>
              <CategoryPill
                label={t("explore.all")}
                href={buildExploreHref({ q: q || undefined, locale })}
                active={!category}
              >
                {t("explore.all")}
              </CategoryPill>
              {CATEGORIES.map((item) => (
                <CategoryPill
                  key={item.slug}
                  label={categoryLabel(item.slug, locale)}
                  href={buildExploreHref({
                    q: q || undefined,
                    category: item.slug,
                    locale,
                  })}
                  active={category === item.slug}
                >
                  {categoryLabel(item.slug, locale)}
                </CategoryPill>
              ))}
            </>
          )}
        </div>
      </div>

      <section className="mt-8">
        {hasError ? (
          <ErrorState
            title={
              isProjects ? t("explore.projectsUnavailable") : t("explore.errorTitle")
            }
            description={
              isProjects
                ? t("explore.projectsErrorDescription")
                : t("explore.errorDescription")
            }
            actionLabel={t("explore.retry")}
            actionHref={buildExploreHref({
              q: q || undefined,
              category: isProjects ? undefined : category || undefined,
              page,
              locale,
              view: isProjects ? "projects" : undefined,
              content_type: isProjects ? contentType : undefined,
            })}
          />
        ) : pageOutOfBounds ? (
          <EmptyState
            title={t("explore.outOfBoundsTitle")}
            description={
              isProjects
                ? t("projects.outOfBoundsDescription", {
                    total: projectCountLabel(data?.total ?? 0, locale),
                  })
                : t("explore.outOfBoundsDescription", {
                    total: modelCountLabel(data?.total ?? 0, undefined, locale),
                  })
            }
            action={
              <ButtonLink href={lastPageHref} variant="secondary" size="sm">
                {t("explore.lastPage")}
              </ButtonLink>
            }
            icon={<Icon name="search" className="h-5 w-5" />}
          />
        ) : projectData && projectData.projects.length > 0 ? (
          <>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {projectData.projects.map((project) => (
                <ProjectCard key={project.id} locale={locale} project={project} />
              ))}
            </div>
            <div className="mt-8">
              <Pagination
                page={page}
                totalPages={totalPages}
                buildHref={(nextPage) =>
                  buildExploreHref({
                    q: q || undefined,
                    page: nextPage,
                    locale,
                    view: "projects",
                    content_type: contentType,
                  })
                }
                locale={locale}
              />
            </div>
          </>
        ) : modelData && modelData.models.length > 0 ? (
          <>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {modelData.models.map((model) => (
                <ModelCard key={model.id} model={model} locale={locale} />
              ))}
            </div>
            <div className="mt-8">
              <Pagination
                page={page}
                totalPages={totalPages}
                buildHref={(nextPage) =>
                  buildExploreHref({
                    q: q || undefined,
                    category: category || undefined,
                    page: nextPage,
                    locale,
                  })
                }
                locale={locale}
              />
            </div>
          </>
        ) : (
          <EmptyState
            title={
              isProjects
                ? t(
                    q || contentType
                      ? "explore.projectsEmptyTitle"
                      : "explore.projectsEmptyAllTitle",
                  )
                : t("explore.emptyTitle")
            }
            description={
              isProjects
                ? t(
                    q || contentType
                      ? "explore.projectsEmptyDescription"
                      : "explore.projectsEmptyAllDescription",
                  )
                : q || category
                  ? t("explore.emptyDescriptionFiltered")
                  : t("explore.emptyDescriptionEmpty")
            }
            action={
              <ButtonLink
                href={
                  isProjects
                    ? buildExploreHref({ q: q || undefined, view: "projects", locale })
                    : buildExploreHref({ q: q || undefined, locale })
                }
                variant="secondary"
                size="sm"
              >
                {t("explore.browseAll")}
              </ButtonLink>
            }
            icon={<Icon name="search" className="h-5 w-5" />}
          />
        )}
      </section>
    </main>
  );
}