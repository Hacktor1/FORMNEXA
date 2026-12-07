import { CategoryPill } from "../../components/filters/category-pill";
import { ModelCard } from "../../components/cards/model-card";
import { SearchBar } from "../../components/search/search-bar";
import { EmptyState } from "../../components/ui/empty-state";
import { ErrorState } from "../../components/ui/error-state";
import { ButtonLink } from "../../components/ui/button-link";
import { Icon } from "../../components/ui/icon";
import { Pagination } from "../../components/pagination/pagination";
import { fetchModels, type ModelsResponse } from "../../lib/api";
import { CATEGORIES } from "../../lib/categories";
import { buildExploreHref } from "../../lib/explore-href";
import { modelRangeLabel } from "../../lib/count";
import type { Metadata } from "next";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Hledat a procházet 3D modely",
  description:
    "Prohledávejte 3D modely FORMNEXY podle názvu, popisu, autora, kategorie a licence.",
};

type SearchParams = Promise<{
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

export default async function ExplorePage({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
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

  const allHref = buildExploreHref({ q: q || undefined });
  const totalPages = data
    ? Math.max(1, Math.ceil(data.total / data.limit))
    : 1;
  const pageOutOfBounds = Boolean(data && data.total > 0 && page > totalPages);
  const lastPageHref = buildExploreHref({
    q: q || undefined,
    category: category || undefined,
    page: totalPages,
  });

  return (
    <main className="mx-auto w-full max-w-7xl px-4 pb-16 pt-8 sm:px-6 sm:pt-12 lg:px-8">
      <header className="flex flex-col gap-4 border-b border-border pb-6 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-eyebrow">Knihovna</p>
          <h1 className="text-h1 mt-2">Hledejte a procházejte modely</h1>
          <p className="text-small mt-2 max-w-2xl text-muted">
            Výsledky zahrnují jen modely, které jsou k dispozici v databázi.
          </p>
        </div>
        <p className="text-meta text-muted">
          {hasError
            ? "Knihovna nedostupná"
            : data
              ? `Zobrazeno ${modelRangeLabel(data.offset, data.limit, data.total)}`
              : ""}
        </p>
      </header>

      <div className="mt-6 flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div className="w-full lg:max-w-xl">
          <SearchBar
            action="/explore"
            defaultValue={q}
            name="q"
            placeholder="Hledejte model, kategorii nebo autor…"
            label="Hledat model"
          />
        </div>
        <div className="flex flex-wrap gap-2">
          <CategoryPill label="Všechny" href={allHref} active={!category}>
            Všechny
          </CategoryPill>
          {CATEGORIES.map((item) => (
            <CategoryPill
              key={item.slug}
              label={item.label}
              href={buildExploreHref({
                q: q || undefined,
                category: item.slug,
              })}
              active={category === item.slug}
            >
              {item.label}
            </CategoryPill>
          ))}
        </div>
      </div>

      <section className="mt-8">
        {hasError ? (
          <ErrorState
            title="Nepodařilo se načíst knihovnu"
            description="Zkontrolujte dostupnost API a zkuste to znovu. Vyhledávání a kategorie zůstávají k dispozici."
            actionLabel="Zkusit znovu"
            actionHref={buildExploreHref({
              q: q || undefined,
              category: category || undefined,
              page,
            })}
          />
        ) : pageOutOfBounds ? (
          <EmptyState
            title="Strana neexistuje"
            description={`Knihovna obsahuje ${data?.total ?? 0} modelů. Zkuste jinou stránku nebo prohledejte znovu.`}
            action={
              <ButtonLink href={lastPageHref} variant="secondary" size="sm">
                Přejít na poslední stranu
              </ButtonLink>
            }
            icon={<Icon name="search" className="h-5 w-5" />}
          />
        ) : data && data.models.length > 0 ? (
          <>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {data.models.map((model) => (
                <ModelCard key={model.id} model={model} />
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
                  })
                }
              />
            </div>
          </>
        ) : (
          <EmptyState
            title="Žádné modely neodpovídají hledání"
            description={
              q || category
                ? "Zkuste obecnější hledání nebo jinou kategorii."
                : "Knihovna je zatím prázdná."
            }
            action={
              <ButtonLink href="/explore" variant="secondary" size="sm">
                Prohledat celou knihovnu
              </ButtonLink>
            }
            icon={<Icon name="search" className="h-5 w-5" />}
          />
        )}
      </section>
    </main>
  );
}