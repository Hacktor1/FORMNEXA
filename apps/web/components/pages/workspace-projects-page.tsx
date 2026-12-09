import Link from "next/link";
import { EmptyState } from "../ui/empty-state";
import { ErrorState } from "../ui/error-state";
import { Icon } from "../ui/icon";
import { Pagination } from "../pagination/pagination";
import { ProjectCard } from "../projects/project-card";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import type {
  ProjectListResponse,
  ProjectStatus,
  ProjectVisibility,
} from "../../lib/api";
import { fetchMyProjects } from "../../lib/server-api";

const PAGE_SIZE = 12;

type StatusFilter = "all" | ProjectStatus;
type VisibilityFilter = "all" | ProjectVisibility;

type FilterHrefInput = {
  status: StatusFilter;
  visibility: VisibilityFilter;
  page: number;
};

type WorkspaceProjectsSearchParams = {
  status?: string | string[];
  visibility?: string | string[];
  page?: string | string[];
};

const STATUS_OPTIONS: Array<{
  value: StatusFilter;
  labelKey:
    | "workspace.total"
    | "workspace.drafts"
    | "workspace.published";
}> = [
  { value: "all", labelKey: "workspace.total" },
  { value: "draft", labelKey: "workspace.drafts" },
  { value: "published", labelKey: "workspace.published" },
];

const VISIBILITY_OPTIONS: Array<{
  value: VisibilityFilter;
  labelKey:
    | "workspace.total"
    | "workspace.private"
    | "workspace.unlisted"
    | "workspace.public";
}> = [
  { value: "all", labelKey: "workspace.total" },
  { value: "private", labelKey: "workspace.private" },
  { value: "unlisted", labelKey: "workspace.unlisted" },
  { value: "public", labelKey: "workspace.public" },
];

function firstParam(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function parseFilter<T extends string>(
  value: string | string[] | undefined,
  allowed: readonly T[],
): T {
  const candidate = firstParam(value);
  return candidate && allowed.includes(candidate as T)
    ? (candidate as T)
    : ("all" as T);
}

function parsePage(value: string | string[] | undefined): number {
  const parsed = Number.parseInt(firstParam(value) ?? "1", 10);
  return Number.isFinite(parsed) && parsed >= 1 ? parsed : 1;
}

function buildFilterHref(
  locale: Locale,
  { status, visibility, page }: FilterHrefInput,
): string {
  const params = new URLSearchParams();
  if (status !== "all") params.set("status", status);
  if (visibility !== "all") params.set("visibility", visibility);
  if (page > 1) params.set("page", String(page));
  const suffix = params.toString();
  return `${localizedPath("/workspace/projects", locale)}${
    suffix ? `?${suffix}` : ""
  }`;
}

function filterClasses(active: boolean): string {
  return [
    "inline-flex h-9 items-center rounded-md border px-3 text-sm font-medium transition-colors",
    active
      ? "border-accent bg-accent text-accent-foreground"
      : "border-border bg-surface text-muted hover:bg-surface-2 hover:text-foreground",
  ].join(" ");
}

export async function WorkspaceProjectsPage({
  locale,
  searchParams,
}: {
  locale: Locale;
  searchParams: Promise<WorkspaceProjectsSearchParams>;
}) {
  const t = getT(locale);
  const params = await searchParams;
  const status = parseFilter<StatusFilter>(params.status, [
    "all",
    "draft",
    "published",
  ]);
  const visibility = parseFilter<VisibilityFilter>(params.visibility, [
    "all",
    "private",
    "unlisted",
    "public",
  ]);
  const page = parsePage(params.page);
  const offset = (page - 1) * PAGE_SIZE;
  const hasFilters = status !== "all" || visibility !== "all";

  let data: ProjectListResponse | null = null;
  let hasError = false;

  try {
    data = await fetchMyProjects(PAGE_SIZE, offset, {
      status: status === "all" ? undefined : status,
      visibility: visibility === "all" ? undefined : visibility,
    });
  } catch {
    hasError = true;
  }

  if (hasError) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
        <ErrorState
          title={t("workspace.errorTitle")}
          description={t("workspace.errorDescription")}
          actionLabel={t("common.retry")}
          actionHref={localizedPath("/workspace/projects", locale)}
          locale={locale}
        />
      </div>
    );
  }

  const totalPages = Math.max(1, Math.ceil((data?.total ?? 0) / PAGE_SIZE));
  const pageOutOfBounds = Boolean(
    data && data.total > 0 && page > totalPages,
  );
  const emptyFiltered = Boolean(data && data.total === 0 && hasFilters);
  const start = data ? data.offset + 1 : 0;
  const end = data ? Math.min(data.offset + data.projects.length, data.total) : 0;

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-eyebrow">{t("workspace.title")}</p>
          <h1 className="text-h1 mt-2">{t("workspace.projectsTitle")}</h1>
          <p className="text-small mt-2 max-w-2xl text-muted">
            {t("workspace.projectsSubtitle")}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            href={localizedPath("/workspace/projects/new", locale)}
            className="inline-flex h-10 items-center gap-2 rounded-md bg-accent px-4 text-sm font-medium text-background transition-colors hover:bg-accent-strong"
          >
            <Icon name="plus" className="h-4 w-4" />
            {t("workspace.newProject")}
          </Link>
        </div>
      </div>

      <section
        aria-labelledby="workspace-project-filters"
        className="mt-8 rounded-2xl border border-border bg-surface p-4 shadow-sm"
      >
        <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
          <div className="flex flex-col gap-2">
            <p
              id="workspace-project-filters"
              className="text-xs font-medium uppercase tracking-wide text-muted"
            >
              {t("workspace.filterStatus")}
            </p>
            <div className="flex flex-wrap gap-2">
              {STATUS_OPTIONS.map((option) => (
                <Link
                  key={option.value}
                  href={buildFilterHref(locale, {
                    status: option.value,
                    visibility,
                    page: 1,
                  })}
                  className={filterClasses(status === option.value)}
                  aria-current={status === option.value ? "page" : undefined}
                >
                  {t(option.labelKey)}
                </Link>
              ))}
            </div>
          </div>
          <div className="flex flex-col gap-2">
            <p className="text-xs font-medium uppercase tracking-wide text-muted">
              {t("workspace.filterVisibility")}
            </p>
            <div className="flex flex-wrap gap-2">
              {VISIBILITY_OPTIONS.map((option) => (
                <Link
                  key={option.value}
                  href={buildFilterHref(locale, {
                    status,
                    visibility: option.value,
                    page: 1,
                  })}
                  className={filterClasses(visibility === option.value)}
                  aria-current={visibility === option.value ? "page" : undefined}
                >
                  {t(option.labelKey)}
                </Link>
              ))}
            </div>
          </div>
        </div>
      </section>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <p className="text-small text-muted">
          {hasError
            ? ""
            : data && data.total === 0
              ? emptyFiltered
                ? t("workspace.noMatchesDescription")
                : t("workspace.projectsEmptyDescription")
              : data
                ? t("workspace.pageInfo", {
                    start: String(start),
                    end: String(end),
                    total: String(data.total),
                  })
                : ""}
        </p>
        {hasFilters ? (
          <Link
            href={localizedPath("/workspace/projects", locale)}
            className="text-sm font-medium text-accent-strong hover:underline"
          >
            {t("workspace.clearFilters")}
          </Link>
        ) : null}
      </div>

      <section className="mt-6">
        {pageOutOfBounds ? (
          <ErrorState
            title={t("projects.outOfBoundsDescription", {
              total: String(data?.total ?? 0),
            })}
            description={t("projects.errorDescription")}
            actionLabel={t("projects.lastPage")}
            actionHref={buildFilterHref(locale, {
              status,
              visibility,
              page: totalPages,
            })}
            locale={locale}
          />
        ) : data && data.projects.length === 0 ? (
          <EmptyState
            icon={
              <Icon
                name={emptyFiltered ? "search" : "folder"}
                className="h-5 w-5"
              />
            }
            title={
              emptyFiltered
                ? t("workspace.noMatchesTitle")
                : t("workspace.projectsEmptyTitle")
            }
            description={
              emptyFiltered
                ? t("workspace.noMatchesDescription")
                : t("workspace.projectsEmptyDescription")
            }
            action={
              emptyFiltered ? (
                <Link
                  href={localizedPath("/workspace/projects", locale)}
                  className="inline-flex h-9 items-center gap-2 rounded-md border border-border px-3 text-sm font-medium text-foreground transition-colors hover:bg-surface-2"
                >
                  {t("workspace.clearFilters")}
                </Link>
              ) : (
                <Link
                  href={localizedPath("/workspace/projects/new", locale)}
                  className="inline-flex h-9 items-center gap-2 rounded-md bg-accent px-3 text-sm font-medium text-background transition-colors hover:bg-accent-strong"
                >
                  <Icon name="plus" className="h-4 w-4" />
                  {t("workspace.newProject")}
                </Link>
              )
            }
          />
        ) : data ? (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {data.projects.map((project) => (
                <ProjectCard
                  key={project.id}
                  locale={locale}
                  project={project}
                  owned
                />
              ))}
            </div>
            <div className="mt-8">
              <Pagination
                page={page}
                totalPages={totalPages}
                buildHref={(nextPage) =>
                  buildFilterHref(locale, {
                    status,
                    visibility,
                    page: nextPage,
                  })
                }
                locale={locale}
              />
            </div>
          </>
        ) : null}
      </section>
    </div>
  );
}