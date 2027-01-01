import Link from "next/link";
import { CategoryCard } from "../../components/categories/category-card";
import { ModelCard } from "../../components/cards/model-card";
import { SearchBar } from "../../components/search/search-bar";
import { fetchModels, type ModelsResponse } from "../../lib/api";
import { CATEGORIES } from "../../lib/categories";
import { modelCountLabel } from "../../lib/count";
import { EmptyState } from "../../components/ui/empty-state";
import { ErrorState } from "../../components/ui/error-state";
import { ButtonLink } from "../../components/ui/button-link";
import { Icon, type IconName } from "../../components/ui/icon";
import { getT, type MessageKey } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { buildExploreHref } from "../../lib/explore-href";
import type { Locale } from "../../lib/i18n/types";

const features: Array<{
  icon: IconName;
  title: MessageKey;
  text: MessageKey;
}> = [
  {
    icon: "search",
    title: "feature.searchTitle",
    text: "feature.searchText",
  },
  {
    icon: "grid",
    title: "feature.categoriesTitle",
    text: "feature.categoriesText",
  },
  {
    icon: "tag",
    title: "feature.metadataTitle",
    text: "feature.metadataText",
  },
  {
    icon: "code",
    title: "feature.apiTitle",
    text: "feature.apiText",
  },
];

export async function HomePage({ locale }: { locale: Locale }) {
  const t = getT(locale);
  let data: ModelsResponse | null = null;
  let hasError = false;

  try {
    data = await fetchModels(undefined, undefined, 12);
  } catch {
    hasError = true;
  }

  const models = data?.models ?? [];
  const heroModel = models[0];
  const featured = models.slice(1);
  const libraryHref = localizedPath("/explore", locale);

  return (
    <main>
      <section className="relative overflow-hidden border-b border-border">
        <div className="bg-grid pointer-events-none absolute inset-0" aria-hidden="true" />
        <div
          className="pointer-events-none absolute inset-0 bg-linear-to-b from-bg/90 via-bg/70 to-bg"
          aria-hidden="true"
        />
        <div className="relative mx-auto w-full max-w-7xl px-4 py-10 sm:px-6 sm:py-14 lg:py-16">
          <div className="grid gap-10 lg:grid-cols-[1.05fr_0.95fr] lg:items-center">
            <div>
              <p className="text-eyebrow flex items-center gap-3"><span aria-hidden="true" className="h-px w-8 bg-accent" />{t("home.eyebrow")}</p>
              <h1 className="text-display mt-4 max-w-3xl">{t("home.title")}</h1>
              <p className="text-lead mt-5 max-w-2xl">{t("home.lead")}</p>

              <div className="mt-7 max-w-2xl">
                <SearchBar
                  action={libraryHref}
                  name="q"
                  placeholder={t("home.searchPlaceholder")}
                  label={t("home.searchLabel")}
                  locale={locale}
                />
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
                <span className="text-faint">{t("home.examplePrefix")}</span>
                {["robot", "rack", "lock"].map((term) => (
                  <Link
                    key={term}
                    href={buildExploreHref({ q: term, locale })}
                    className="rounded-md border border-border bg-surface px-2.5 py-1 text-muted transition-colors hover:border-border-strong hover:text-foreground"
                  >
                    {term}
                  </Link>
                ))}
              </div>

              <div className="mt-6 flex flex-wrap items-center gap-3">
                <ButtonLink href={libraryHref} variant="primary" size="lg">
                  {t("home.browseLibrary")}
                  <Icon name="arrow-right" className="h-4 w-4" />
                </ButtonLink>
                <ButtonLink href="#categories" variant="ghost" size="lg">
                  {t("home.categories")}
                </ButtonLink>
              </div>

              <p className="text-meta mt-4">
                {hasError
                  ? t("home.errorTitle")
                  : `${t("home.showing")} ${modelCountLabel(
                      models.length,
                      data?.total,
                      locale,
                    )}`}
              </p>
            </div>

            <div className="lg:pl-4">
              <div className="mb-3 flex items-center justify-between gap-3">
                <p className="text-eyebrow">{t("home.featuredLabel")}</p>
                <Icon
                  name="cube"
                  className="h-4 w-4 text-faint"
                  aria-hidden="true"
                />
              </div>
              {heroModel ? (
                <ModelCard
                  model={heroModel}
                  priority
                  sizes="(max-width: 1024px) 100vw, 42vw"
                  locale={locale}
                />
              ) : hasError ? (
                <EmptyState
                  title={t("home.emptyErrorTitle")}
                  description={t("home.emptyErrorDescription")}
                  action={
                    <ButtonLink href={libraryHref} variant="secondary" size="sm">
                      {t("home.emptyOpenLibrary")}
                    </ButtonLink>
                  }
                  icon={<Icon name="cube" className="h-5 w-5" />}
                />
              ) : (
                <EmptyState
                  title={t("home.noModelsTitle")}
                  description={t("home.noModelsDescription")}
                  action={
                    <ButtonLink href={libraryHref} variant="secondary" size="sm">
                      {t("home.noModelsAction")}
                    </ButtonLink>
                  }
                  icon={<Icon name="cube" className="h-5 w-5" />}
                />
              )}
            </div>
          </div>
        </div>
      </section>

      <section className="border-b border-border">
        <div className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {features.map((feature) => (
              <div
                key={feature.title}
                className="rounded-xl border border-border bg-surface p-4"
              >
                <div className="grid h-9 w-9 place-items-center rounded-lg border border-border bg-surface-2 text-accent-strong">
                  <Icon name={feature.icon} className="h-4 w-4" />
                </div>
                <h2 className="text-h3 mt-3">{t(feature.title)}</h2>
                <p className="text-small mt-1">{t(feature.text)}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="categories" className="scroll-mt-24 border-b border-border">
        <div className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 sm:py-16 lg:px-8">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-eyebrow">{t("home.categoriesEyebrow")}</p>
              <h2 className="text-h2 mt-2">{t("home.categoriesTitle")}</h2>
            </div>
            <ButtonLink href={libraryHref} variant="ghost" size="sm">
              {t("home.allModels")}
              <Icon name="arrow-right" className="h-4 w-4" />
            </ButtonLink>
          </div>
          <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {CATEGORIES.map((category) => (
              <CategoryCard
                key={category.slug}
                category={category}
                locale={locale}
              />
            ))}
          </div>
        </div>
      </section>

      <section className="bg-surface/40">
        <div className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 sm:py-16 lg:px-8">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-eyebrow">{t("home.libraryEyebrow")}</p>
              <h2 className="text-h2 mt-2">{t("home.libraryTitle")}</h2>
              <p className="text-small mt-1">
                {hasError
                  ? t("home.errorTitle")
                  : `${t("home.showing")} ${modelCountLabel(
                      featured.length,
                      data?.total,
                      locale,
                    )}`}
              </p>
            </div>
            <ButtonLink href={libraryHref} variant="secondary" size="sm">
              {t("home.libraryAction")}
              <Icon name="arrow-right" className="h-4 w-4" />
            </ButtonLink>
          </div>

          <div className="mt-6">
            {hasError ? (
              <ErrorState
                title={t("home.errorTitle")}
                description={t("home.errorDescription")}
                actionLabel={t("home.errorAction")}
                actionHref={libraryHref}
              />
            ) : featured.length > 0 ? (
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                {featured.map((model) => (
                  <ModelCard
                    key={model.id}
                    model={model}
                    locale={locale}
                  />
                ))}
              </div>
            ) : (
              <EmptyState
                title={t("home.noMoreTitle")}
                description={t("home.noMoreDescription")}
                action={
                  <ButtonLink href={libraryHref} variant="secondary" size="sm">
                    {t("home.noMoreAction")}
                  </ButtonLink>
                }
                icon={<Icon name="cube" className="h-5 w-5" />}
              />
            )}
          </div>
        </div>
      </section>
    </main>
  );
}