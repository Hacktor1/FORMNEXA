import Link from "next/link";
import { CategoryPill } from "../../components/filters/category-pill";
import { ModelCard } from "../../components/cards/model-card";
import { SearchBar } from "../../components/search/search-bar";
import { EmptyState } from "../../components/ui/empty-state";
import { ErrorState } from "../../components/ui/error-state";
import { ButtonLink } from "../../components/ui/button-link";
import { Icon } from "../../components/ui/icon";
import { fetchModels, type ModelsResponse } from "../../lib/api";
import { CATEGORIES, categoryHref, categoryLabel } from "../../lib/categories";
import { modelCountLabel } from "../../lib/count";

export const dynamic = "force-dynamic";

type SearchParams = Promise<{
  q?: string | string[];
  category?: string | string[];
}>;

function firstParam(value: string | string[] | undefined): string | undefined {
  if (Array.isArray(value)) {
    return value[0];
  }
  return value;
}

export default async function ExplorePage({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
  const params = await searchParams;
  const q = (firstParam(params.q) ?? "").trim();
  const category = (firstParam(params.category) ?? "").trim();

  let data: ModelsResponse | null = null;
  let hasError = false;

  try {
    data = await fetchModels(q || undefined, category || undefined, 100);
  } catch {
    hasError = true;
  }

  const hasFilters = Boolean(q || category);
  const allHref = categoryHref(undefined, q || undefined);

  return (
    <main>
      <section className="border-b border-border bg-surface/40">
        <div className="mx-auto w-full max-w-7xl px-4 py-10 sm:px-6 sm:py-14 lg:px-8">
          <p className="text-eyebrow">Model library</p>
          <h1 className="text-h1 mt-3 max-w-3xl">Prohledávejte knihovnu</h1>
          <p className="text-lead mt-3 max-w-2xl">
            Hledejte podle názvu, popisu nebo slugu. Filtry kategorie ovládají
            výsledky přímo v API.
          </p>

          <div className="mt-6 max-w-2xl">
            <SearchBar
              action="/explore"
              name="q"
              defaultValue={q}
              placeholder="Hledejte model, kategorii nebo autor…"
              label="Hledat model"
              hiddenCategory={category || undefined}
            />
          </div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div
            className="flex flex-wrap gap-2"
            role="group"
            aria-label="Filtr podle kategorie"
          >
            <CategoryPill
              label="Všechny"
              href={allHref}
              active={!category}
            />
            {CATEGORIES.map((item) => (
              <CategoryPill
                key={item.slug}
                label={item.label}
                href={categoryHref(item.slug, q || undefined)}
                active={category === item.slug}
              />
            ))}
          </div>

          <div className="text-meta">
            {data
              ? `Zobrazeno ${modelCountLabel(data.models.length)}`
              : hasError
                ? "Knihovna nedostupná"
                : "Načítání…"}
          </div>
        </div>

        {hasFilters ? (
          <div className="mt-3 flex flex-wrap items-center gap-2 text-sm text-muted">
            <span>
              {q ? `Hledání: „${q}“` : null}
              {q && category ? " · " : null}
              {category ? `Kategorie: ${categoryLabel(category)}` : null}
            </span>
            <Link
              href="/explore"
              className="text-accent underline-offset-4 hover:underline"
            >
              Vymazat filtry
            </Link>
          </div>
        ) : null}
      </section>

      <section className="mx-auto w-full max-w-7xl px-4 pb-16 pt-4 sm:px-6 sm:pb-20 lg:px-8">
        {hasError ? (
          <ErrorState
            title="Nepodařilo se načíst modely"
            description="Zkontrolujte dostupnost API a zkuste to znovu. Změna hledání může pomoci, pokud je problém dočasný."
            actionLabel="Zkusit znovu"
            actionHref="/explore"
          />
        ) : data && data.models.length > 0 ? (
          <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {data.models.map((model) => (
              <li key={model.id}>
                <ModelCard model={model} />
              </li>
            ))}
          </ul>
        ) : data ? (
          <EmptyState
            title="Nic nebylo nalezeno"
            description={
              q || category
                ? "Zkuste jiný výraz nebo vypněte filtr kategorie."
                : "Knihovna je zatím prázdná."
            }
            action={
              <ButtonLink href="/explore" variant="secondary" size="sm">
                Zobrazit všechny modely
              </ButtonLink>
            }
            icon={<Icon name="search" className="h-5 w-5" />}
          />
        ) : null}
      </section>
    </main>
  );
}