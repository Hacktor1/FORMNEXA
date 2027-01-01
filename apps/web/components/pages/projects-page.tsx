import { ComponentSearch } from "../projects/component-search";
import Link from "next/link";
import { Badge } from "../ui/badge";
import { CategoryPill } from "../filters/category-pill";
import { EmptyState } from "../ui/empty-state";
import { ErrorState } from "../ui/error-state";
import { Icon } from "../ui/icon";
import { ProjectCard } from "../projects/project-card";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { modelRangeLabel, projectCountLabel } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";
import { ApiError, type ProjectListResponse } from "../../lib/api";
import { fetchPublicProjects } from "../../lib/server-api";

type SearchParams = {
  q?: string | string[];
  offset?: string | string[];
  content_type?: string | string[];
};

function first(value: string | string[] | undefined): string {
  return Array.isArray(value) ? (value[0] ?? "") : (value ?? "");
}

function parseContentType(
  value: string | string[] | undefined,
): "3d_model" | "image" | "mixed" | "none" | undefined {
  const candidate = first(value);
  return candidate === "3d_model" ||
    candidate === "image" ||
    candidate === "mixed" ||
    candidate === "none"
    ? candidate
    : undefined;
}

export async function ProjectsPage({
  locale,
  searchParams,
}: {
  locale: Locale;
  searchParams: SearchParams | Promise<SearchParams>;
}) {
  const t = getT(locale);
  const params = await searchParams;
  const query = first(params.q).trim();
  const contentType = parseContentType(params.content_type);
  const modelsHref = localizedPath("/explore", locale);
  const offset = Math.max(0, Number(first(params.offset)) || 0);
  const limit = 12;

  const filters: Parameters<typeof fetchPublicProjects>[0] = {
    query: query || undefined,
    limit,
    offset,
  };
  if (contentType) {
    filters.contentType = contentType;
  }

  let data: ProjectListResponse;
  try {
    data = await fetchPublicProjects(filters);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return (
        <div className="mx-auto w-full max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
          <EmptyState
            icon={<Icon name="folder" className="h-5 w-5" />}
            title={t("projects.emptyAllTitle")}
            description={t("projects.emptyAllDescription")}
          />
        </div>
      );
    }
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
        <ErrorState
          title={t("projects.unavailable")}
          description={t("projects.errorDescription")}
          actionLabel={t("common.retry")}
          actionHref={localizedPath("/projects", locale)}
          locale={locale}
        />
      </div>
    );
  }

  const href = (
    nextOffset: number,
    nextContentType:
      | "3d_model"
      | "image"
      | "mixed"
      | "none"
      | null
      | undefined = contentType,
  ) => {
    const params = new URLSearchParams();
    if (query) params.set("q", query);
    if (nextContentType) params.set("content_type", nextContentType);
    if (nextOffset > 0) params.set("offset", String(nextOffset));
    const suffix = params.toString();
    return `${localizedPath("/projects", locale)}${suffix ? `?${suffix}` : ""}`;
  };

  const hasPrevious = offset > 0;
  const creators = new Map(data.projects.map(({ creator }) => [creator.slug, creator.display_name]));
  const hasNext = offset + data.projects.length < data.total;
  const outOfBounds = data.total > 0 && offset >= data.total;

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-h2">{t("projects.title")}</h1>
          <p className="text-small mt-1 text-muted">{t("projects.subtitle")}</p>
          <Link
            href={modelsHref}
            className="mt-2 inline-flex items-center gap-1.5 text-sm font-medium text-accent-strong hover:underline"
          >
            <Icon name="grid" className="h-4 w-4" />
            {t("projects.browseModels")}
          </Link>
        </div>
        <Badge tone="neutral">
          {projectCountLabel(data.total, locale)}
        </Badge>
      </div>

      <ComponentSearch locale={locale} />
      <form
        action={localizedPath("/projects", locale)}
        method="get"
        className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center"
      >
        <label className="flex-1">
          <span className="sr-only">{t("projects.searchLabel")}</span>
          <input
            name="q"
            defaultValue={query}
            placeholder={t("projects.searchPlaceholder")}
            className="h-10 w-full rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
          {contentType ? (
            <input type="hidden" name="content_type" value={contentType} />
          ) : null}
        </label>
        <button
          type="submit"
          className="inline-flex h-10 items-center justify-center gap-2 rounded-md border border-border bg-surface-2 px-4 text-sm text-foreground transition-colors hover:bg-elevated"
        >
          <Icon name="search" className="h-4 w-4" />
          {t("projects.search")}
        </button>
      </form>

      <div className="mt-3 flex flex-wrap gap-2">
        <CategoryPill
          label={t("explore.all")}
          href={href(0, null)}
          active={!contentType}
        >
          {t("explore.all")}
        </CategoryPill>
        <CategoryPill
          label={t("projects.contentType3d")}
          href={href(0, "3d_model")}
          active={contentType === "3d_model"}
        >
          {t("projects.contentType3d")}
        </CategoryPill>
        <CategoryPill
          label={t("projects.contentTypeImage")}
          href={href(0, "image")}
          active={contentType === "image"}
        >
          {t("projects.contentTypeImage")}
        </CategoryPill>
        <CategoryPill
          label={t("projects.contentTypeMixed")}
          href={href(0, "mixed")}
          active={contentType === "mixed"}
        >
          {t("projects.contentTypeMixed")}
        </CategoryPill>
        <CategoryPill
          label={t("projects.contentTypeNone")}
          href={href(0, "none")}
          active={contentType === "none"}
        >
          {t("projects.contentTypeNone")}
        </CategoryPill>
      </div>

      {data.total === 0 ? (
        <div className="mt-6">
          <EmptyState
            icon={<Icon name="search" className="h-5 w-5" />}
            title={query ? t("projects.emptyTitle") : t("projects.emptyAllTitle")}
            description={
              query ? t("projects.emptyDescription") : t("projects.emptyAllDescription")
            }
          />
        </div>
      ) : outOfBounds ? (
        <div className="mt-6">
          <ErrorState
            title={t("projects.outOfBoundsDescription", { total: String(data.total) })}
            description={t("projects.errorDescription")}
            actionLabel={t("projects.lastPage")}
            actionHref={href(0)}
            locale={locale}
          />
        </div>
      ) : (
        <>
          <details className="mt-5 rounded-xl border border-border bg-surface p-4">
            <summary className="cursor-pointer">{locale === "cs" ? "Autoři na této stránce" : "Creators on this page"} · {creators.size}</summary>
            <div className="mt-3 flex flex-wrap gap-2">
              {Array.from(creators, ([slug, name]) => (
                <Link key={slug} className="flex items-center gap-2 break-all rounded-lg border border-border px-3 py-2 text-sm hover:text-accent-strong motion-safe:transition-colors"
                  href={localizedPath("/creator/" + slug, locale)}>
                  <Icon name="user" className="size-4" />{name}
                </Link>
              ))}
            </div>
          </details>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.projects.map((project) => (
              <ProjectCard key={project.id} locale={locale} project={project} />
            ))}
          </div>

          <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-5">
            <p className="text-small text-muted">
              {modelRangeLabel(offset, limit, data.total, locale)}
            </p>
            <div className="flex flex-wrap items-center gap-2">
              {hasPrevious ? (
                <Link
                  href={href(offset - limit)}
                  className="rounded-md border border-border bg-surface-2 px-3 py-2 text-sm text-foreground transition-colors hover:bg-elevated"
                >
                  {t("common.back")}
                </Link>
              ) : null}
              {hasNext ? (
                <Link
                  href={href(offset + limit)}
                  className="rounded-md border border-border bg-surface-2 px-3 py-2 text-sm text-foreground transition-colors hover:bg-elevated"
                >
                  {t("projects.lastPage")}
                </Link>
              ) : null}
            </div>
          </div>
        </>
      )}
    </div>
  );
}