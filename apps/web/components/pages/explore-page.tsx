import { CategoryPill } from "../../components/filters/category-pill";
import { ModelCard } from "../../components/cards/model-card";
import { SearchBar } from "../../components/search/search-bar";
import { EmptyState } from "../../components/ui/empty-state";
import { ErrorState } from "../../components/ui/error-state";
import { ButtonLink } from "../../components/ui/button-link";
import { Icon } from "../../components/ui/icon";
import { Pagination } from "../../components/pagination/pagination";
import { fetchModels, type ModelsResponse } from "../../lib/api";
import { CATEGORIES, categoryLabel } from "../../lib/categories";
import { buildExploreHref } from "../../lib/explore-href";
import { modelCountLabel, modelRangeLabel } from "../../lib/count";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

export type SearchParams = Promise<{
  q?: string | string[];
  category?: string | string[];
  page?: string | string[];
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
  const offset = (page - 1) * PAGE_SIZE;

  let data: ModelsResponse | null = null;
  let hasError = false;

  try {
    data = await fetchModels(
      q || undefined,
      category || undefined,
      PAGE_SIZE,
      offset,
    );
  } catch {
    hasError = true;
  }

  const allHref = buildExploreHref({ q: q || undefined, locale });
  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.limit)) : 1;
  const pageOutOfBounds = Boolean(data && data.total > 0 && page > totalPages);
  const lastPageHref = buildExploreHref({
    q: q || undefined,
    category: category || undefined,
    page: totalPages,
    locale,
  });
  const libraryHref = localizedPath("/explore", locale);

  return (
    <main className="mx-auto w-full max-w-7xl px-4 pb-16 pt-8 sm:px-6 sm:pt-12 lg:px-8">
      <header className="flex flex-col gap-4 border-b border-border pb-6 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-eyebrow">{t("explore.eyebrow")}</p>
          <h1 className="text-h1 mt-2">{t("explore.title")}</h1>
          <p className="text-small mt-2 max-w-2xl text-muted">
            {t("explore.subtitle")}
          </p>
        </div>
        <p className="text-meta text-muted">
          {hasError
            ? t("explore.unavailable")
            : data
              ? `${t("home.showing")} ${modelRangeLabel(
                  data.offset,
                  data.limit,
                  data.total,
                  locale,
                )}`
              : ""}
        </p>
      </header>

      <div className="mt-6 flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div className="w-full lg:max-w-xl">
          <SearchBar
            action={libraryHref}
            defaultValue={q}
            name="q"
            placeholder={t("explore.searchPlaceholder")}
            label={t("explore.searchLabel")}
            locale={locale}
          />
        </div>
        <div className="flex flex-wrap gap-2">
          <CategoryPill
            label={t("explore.all")}
            href={allHref}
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
        </div>
      </div>

      <section className="mt-8">
        {hasError ? (
          <ErrorState
            title={t("explore.errorTitle")}
            description={t("explore.errorDescription")}
            actionLabel={t("explore.retry")}
            actionHref={buildExploreHref({
              q: q || undefined,
              category: category || undefined,
              page,
              locale,
            })}
          />
        ) : pageOutOfBounds ? (
          <EmptyState
            title={t("explore.outOfBoundsTitle")}
            description={t("explore.outOfBoundsDescription", {
              total: modelCountLabel(data?.total ?? 0, undefined, locale),
            })}
            action={
              <ButtonLink href={lastPageHref} variant="secondary" size="sm">
                {t("explore.lastPage")}
              </ButtonLink>
            }
            icon={<Icon name="search" className="h-5 w-5" />}
          />
        ) : data && data.models.length > 0 ? (
          <>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {data.models.map((model) => (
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
            title={t("explore.emptyTitle")}
            description={
              q || category
                ? t("explore.emptyDescriptionFiltered")
                : t("explore.emptyDescriptionEmpty")
            }
            action={
              <ButtonLink href={allHref} variant="secondary" size="sm">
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