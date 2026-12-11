import Link from "next/link";
import { Badge } from "../ui/badge";
import { EmptyState } from "../ui/empty-state";
import { ErrorState } from "../ui/error-state";
import { Icon } from "../ui/icon";
import { Pagination } from "../pagination/pagination";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import type {
  ModelListResponse,
  ModelStatus,
  ModelSummary,
  ModelVisibility,
} from "../../lib/api";
import { fetchMyModels } from "../../lib/server-api";

const PAGE_SIZE = 12;

type StatusFilter = "all" | ModelStatus;
type VisibilityFilter = "all" | ModelVisibility;

type WorkspaceModelsSearchParams = {
  status?: string | string[];
  visibility?: string | string[];
  page?: string | string[];
};

const STATUS_OPTIONS: Array<{
  value: StatusFilter;
  labelKey: "workspace.modelsAll" | "modelStatus.draft" | "modelStatus.published";
}> = [
  { value: "all", labelKey: "workspace.modelsAll" },
  { value: "draft", labelKey: "modelStatus.draft" },
  { value: "published", labelKey: "modelStatus.published" },
];

const VISIBILITY_OPTIONS: Array<{
  value: VisibilityFilter;
  labelKey:
    | "workspace.modelsAll"
    | "modelVisibility.private"
    | "modelVisibility.unlisted"
    | "modelVisibility.public";
}> = [
  { value: "all", labelKey: "workspace.modelsAll" },
  { value: "private", labelKey: "modelVisibility.private" },
  { value: "unlisted", labelKey: "modelVisibility.unlisted" },
  { value: "public", labelKey: "modelVisibility.public" },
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
  { status, visibility, page }: {
    status: StatusFilter;
    visibility: VisibilityFilter;
    page: number;
  },
): string {
  const params = new URLSearchParams();
  if (status !== "all") params.set("status", status);
  if (visibility !== "all") params.set("visibility", visibility);
  if (page > 1) params.set("page", String(page));
  const suffix = params.toString();
  return `${localizedPath("/workspace/models", locale)}${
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

function formatDate(value: string | null, locale: Locale): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(date);
}

function modelStatusTone(model: ModelSummary): "neutral" | "success" | "warning" {
  if (model.status === "published") return "success";
  return model.visibility === "private" ? "neutral" : "warning";
}

function ModelCard({ model, locale }: { model: ModelSummary; locale: Locale }) {
  const t = getT(locale);
  const editHref = localizedPath(`/workspace/models/${model.slug}/edit`, locale);
  const publicHref =
    model.status === "published"
      ? localizedPath(`/models/${model.slug}`, locale)
      : null;

  return (
    <article className="rounded-xl border border-border bg-surface p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <Link
            href={editHref}
            className="text-h4 truncate font-medium text-foreground hover:text-accent-strong"
          >
            {model.title}
          </Link>
          {model.description ? (
            <p className="text-small mt-1 line-clamp-2 text-muted">
              {model.description}
            </p>
          ) : (
            <p className="text-small mt-1 text-faint">
              {t("model.descriptionMissing")}
            </p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge tone={modelStatusTone(model)}>
            {model.status === "published"
              ? t("modelStatus.published")
              : t("modelStatus.draft")}
          </Badge>
          <Badge tone="neutral">
            {model.visibility === "public"
              ? t("modelVisibility.public")
              : model.visibility === "unlisted"
                ? t("modelVisibility.unlisted")
                : t("modelVisibility.private")}
          </Badge>
        </div>
      </div>

      <dl className="mt-4 grid gap-2 text-xs text-muted sm:grid-cols-3">
        <div>
          <dt className="text-faint">{t("model.category")}</dt>
          <dd className="mt-0.5">{model.category ?? t("modelForm.noCategory")}</dd>
        </div>
        <div>
          <dt className="text-faint">{t("model.license")}</dt>
          <dd className="mt-0.5">{model.license?.name ?? t("modelForm.noLicense")}</dd>
        </div>
        <div>
          <dt className="text-faint">{t("model.updated")}</dt>
          <dd className="mt-0.5">{formatDate(model.updated_at, locale)}</dd>
        </div>
      </dl>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-3">
        <div className="flex flex-wrap gap-4 text-sm">
          <Link
            href={editHref}
            className="font-medium text-accent-strong hover:underline"
          >
            {t("workspace.manageModels")}
          </Link>
          {publicHref ? (
            <Link
              href={publicHref}
              className="font-medium text-muted hover:text-foreground hover:underline"
            >
              {t("model.openPublic")}
            </Link>
          ) : null}
        </div>
        <Icon name="cube" className="h-4 w-4 text-faint" aria-hidden="true" />
      </div>
    </article>
  );
}

export async function WorkspaceModelsPage({
  locale,
  searchParams,
}: {
  locale: Locale;
  searchParams: Promise<WorkspaceModelsSearchParams>;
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

  let data: ModelListResponse | null = null;
  let hasError = false;

  try {
    data = await fetchMyModels(PAGE_SIZE, offset, {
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
          title={t("workspace.modelsLoadErrorTitle")}
          description={t("workspace.modelsLoadErrorDescription")}
          actionLabel={t("common.retry")}
          actionHref={localizedPath("/workspace/models", locale)}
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
  const start = pageOutOfBounds ? 0 : data ? data.offset + 1 : 0;
  const end = pageOutOfBounds ? 0 : data ? Math.min(data.offset + data.models.length, data.total) : 0;

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-eyebrow">{t("workspace.title")}</p>
          <h1 className="text-h1 mt-2">{t("workspace.modelsTitle")}</h1>
          <p className="text-small mt-2 max-w-2xl text-muted">
            {t("workspace.modelsSubtitle")}
          </p>
        </div>
        <Link
          href={localizedPath("/workspace/models/new", locale)}
          className="inline-flex h-10 items-center gap-2 rounded-md bg-accent px-4 text-sm font-medium text-background transition-colors hover:bg-accent-strong"
        >
          <Icon name="plus" className="h-4 w-4" />
          {t("workspace.newModel")}
        </Link>
      </div>

      <div className="mt-6 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div
          role="group"
          aria-label={t("workspace.modelsStatusFilter")}
          className="flex flex-wrap gap-2"
        >
          {STATUS_OPTIONS.map((option) => (
            <Link
              key={option.value}
              href={buildFilterHref(locale, {
                status: option.value,
                visibility,
                page: 1,
              })}
              className={filterClasses(status === option.value)}
            >
              {t(option.labelKey)}
            </Link>
          ))}
        </div>
        <div
          role="group"
          aria-label={t("workspace.modelsVisibilityFilter")}
          className="flex flex-wrap gap-2"
        >
          {VISIBILITY_OPTIONS.map((option) => (
            <Link
              key={option.value}
              href={buildFilterHref(locale, {
                status,
                visibility: option.value,
                page: 1,
              })}
              className={filterClasses(visibility === option.value)}
            >
              {t(option.labelKey)}
            </Link>
          ))}
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
        <p>
          {data
            ? t("workspace.modelsShowing", {
                start,
                end,
                total: data.total,
              })
            : t("workspace.modelsShowing", { start: 0, end: 0, total: 0 })}
        </p>
        {hasFilters ? (
          <Link
            href={localizedPath("/workspace/models", locale)}
            className="font-medium text-accent-strong hover:underline"
          >
            {t("workspace.clearFilters")}
          </Link>
        ) : null}
      </div>

      {pageOutOfBounds ? (
        <div
          role="alert"
          className="mt-4 rounded-lg border border-warning/30 bg-warning/10 px-4 py-3 text-sm text-warning"
        >
          {t("workspace.modelsPageOutOfBounds", { total: data?.total ?? 0 })}
        </div>
      ) : null}

      {data && data.models.length === 0 ? (
        pageOutOfBounds ? (
          <div className="mt-6">
            <EmptyState
              icon={<Icon name="cube" className="h-5 w-5" />}
              title={t("workspace.modelsPageOutOfBoundsTitle")}
              description={t("workspace.modelsPageOutOfBounds", {
                total: data?.total ?? 0,
              })}
              action={
                <Link
                  href={localizedPath("/workspace/models", locale)}
                  className="inline-flex h-9 items-center gap-2 rounded-md border border-border px-3 text-sm font-medium text-foreground transition-colors hover:bg-surface-2"
                >
                  {t("workspace.modelsLink")}
                </Link>
              }
            />
          </div>
        ) : emptyFiltered ? (
          <div className="mt-6">
            <EmptyState
              icon={<Icon name="cube" className="h-5 w-5" />}
              title={t("workspace.modelsFilteredEmptyTitle")}
              description={t("workspace.modelsFilteredEmptyDescription")}
              action={
                <Link
                  href={localizedPath("/workspace/models", locale)}
                  className="inline-flex h-9 items-center gap-2 rounded-md border border-border px-3 text-sm font-medium text-foreground transition-colors hover:bg-surface-2"
                >
                  {t("workspace.clearFilters")}
                </Link>
              }
            />
          </div>
        ) : (
          <div className="mt-6">
            <EmptyState
              icon={<Icon name="cube" className="h-5 w-5" />}
              title={t("workspace.modelsEmptyTitle")}
              description={t("workspace.modelsEmptyDescription")}
              action={
                <Link
                  href={localizedPath("/workspace/models/new", locale)}
                  className="inline-flex h-9 items-center gap-2 rounded-md bg-accent px-3 text-sm font-medium text-background transition-colors hover:bg-accent-strong"
                >
                  <Icon name="plus" className="h-4 w-4" />
                  {t("workspace.newModel")}
                </Link>
              }
            />
          </div>
        )
      ) : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data?.models.map((model) => (
            <ModelCard key={model.id} model={model} locale={locale} />
          ))}
        </div>
      )}

      {data && data.total > 0 ? (
        <div className="mt-8">
          <Pagination
            page={page}
            totalPages={totalPages}
            locale={locale}
            buildHref={(nextPage) =>
              buildFilterHref(locale, { status, visibility, page: nextPage })
            }
          />
        </div>
      ) : null}
    </div>
  );
}