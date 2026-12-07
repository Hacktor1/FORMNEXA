import Link from "next/link";
import { CategoryCard } from "../components/categories/category-card";
import { ModelCard } from "../components/cards/model-card";
import { SearchBar } from "../components/search/search-bar";
import { fetchModels, type ModelsResponse } from "../lib/api";
import { CATEGORIES } from "../lib/categories";
import { modelCountLabel } from "../lib/count";
import { EmptyState } from "../components/ui/empty-state";
import { ErrorState } from "../components/ui/error-state";
import { ButtonLink } from "../components/ui/button-link";
import { Icon, type IconName } from "../components/ui/icon";

export const dynamic = "force-dynamic";

const features: Array<{ icon: IconName; title: string; text: string }> = [
  {
    icon: "search",
    title: "Rychlé hledání",
    text: "Hledejte podle názvu, popisu nebo slugu.",
  },
  {
    icon: "grid",
    title: "Kategorie a filtry",
    text: "Procházejte kategorie a upřesněte výsledky.",
  },
  {
    icon: "tag",
    title: "Jednoznačná metadata",
    text: "Autor, licence a licenční podmínky u každého modelu.",
  },
  {
    icon: "code",
    title: "Otevřená API",
    text: "Stačí /api/models; /healthz hlásí stav služby.",
  },
];

export default async function Home() {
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

  return (
    <main>
      <section className="relative overflow-hidden border-b border-border">
        <div className="bg-grid pointer-events-none absolute inset-0" aria-hidden="true" />
        <div
          className="pointer-events-none absolute inset-0 bg-linear-to-b from-bg/90 via-bg/70 to-bg"
          aria-hidden="true"
        />
        <div className="relative mx-auto w-full max-w-7xl px-4 py-14 sm:px-6 sm:py-20 lg:py-28">
          <div className="grid gap-10 lg:grid-cols-[1.05fr_0.95fr] lg:items-center">
            <div>
              <p className="text-eyebrow">3D modelová knihovna</p>
              <h1 className="text-display mt-4 max-w-3xl">
                Objevujte modely, které dělají práci.
              </h1>
              <p className="text-lead mt-5 max-w-2xl">
                FORMNEXA propojuje katalog 3D modelů s rychlým hledáním,
                jasnou kategorizací a přehlednými metadata. Začněte hledat nebo
                projděte kategorie.
              </p>

              <div className="mt-7 max-w-2xl">
                <SearchBar
                  action="/explore"
                  name="q"
                  placeholder="Hledejte model, kategorii nebo autor…"
                  label="Hledat model"
                />
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
                <span className="text-faint">Např.:</span>
                {["robot", "rack", "lock"].map((term) => (
                  <Link
                    key={term}
                    href={`/explore?q=${encodeURIComponent(term)}`}
                    className="rounded-md border border-border bg-surface px-2.5 py-1 text-muted transition-colors hover:border-border-strong hover:text-foreground"
                  >
                    {term}
                  </Link>
                ))}
              </div>

              <div className="mt-6 flex flex-wrap items-center gap-3">
                <ButtonLink href="/explore" variant="primary" size="lg">
                  Prohlédnout knihovnu
                  <Icon name="arrow-right" className="h-4 w-4" />
                </ButtonLink>
                <ButtonLink href="#categories" variant="ghost" size="lg">
                  Kategorie
                </ButtonLink>
              </div>

              <p className="text-meta mt-4">
                {hasError
                  ? "Zatím se nepodařilo načíst modely."
                  : `Zobrazeno ${modelCountLabel(models.length, data?.total)}`}
              </p>
            </div>

            <div className="lg:pl-4">
              <div className="mb-3 flex items-center justify-between gap-3">
                <p className="text-eyebrow">Vybraný model</p>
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
                />
              ) : hasError ? (
                <EmptyState
                  title="Zatím není náhled modelu"
                  description="Modely se zatím nepodařilo načíst. Otevřete knihovnu pro další možnosti."
                  action={
                    <ButtonLink href="/explore" variant="secondary" size="sm">
                      Otevřít knihovnu
                    </ButtonLink>
                  }
                  icon={<Icon name="cube" className="h-5 w-5" />}
                />
              ) : (
                <EmptyState
                  title="Zatím zde nejsou žádné modely"
                  description="Až se do knihovny přidá první model, objeví se zde jeho náhled."
                  action={
                    <ButtonLink href="/explore" variant="secondary" size="sm">
                      Prohledat knihovnu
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
                <h2 className="text-h3 mt-3">{feature.title}</h2>
                <p className="text-small mt-1">{feature.text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="categories" className="scroll-mt-24 border-b border-border">
        <div className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 sm:py-16 lg:px-8">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-eyebrow">Kategorie</p>
              <h2 className="text-h2 mt-2">Procházejte podle oboru</h2>
            </div>
            <ButtonLink href="/explore" variant="ghost" size="sm">
              Všechny modely
              <Icon name="arrow-right" className="h-4 w-4" />
            </ButtonLink>
          </div>
          <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {CATEGORIES.map((category) => (
              <CategoryCard key={category.slug} category={category} />
            ))}
          </div>
        </div>
      </section>

      <section className="bg-surface/40">
        <div className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 sm:py-16 lg:px-8">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-eyebrow">Knihovna</p>
              <h2 className="text-h2 mt-2">Vybrané modely</h2>
              <p className="text-small mt-1">
                {hasError
                  ? "Modely se zatím nepodařilo načíst."
                  : `Zobrazeno ${modelCountLabel(featured.length, data?.total)}`}
              </p>
            </div>
            <ButtonLink href="/explore" variant="secondary" size="sm">
              Prohledat knihovnu
              <Icon name="arrow-right" className="h-4 w-4" />
            </ButtonLink>
          </div>

          <div className="mt-6">
            {hasError ? (
              <ErrorState
                title="Nepodařilo se načíst modely"
                description="Zkontrolujte dostupnost API a zkuste to znovu. Kategorie a navigace zůstávají k dispozici."
                actionLabel="Otevřít knihovnu"
                actionHref="/explore"
              />
            ) : featured.length > 0 ? (
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                {featured.map((model) => (
                  <ModelCard key={model.id} model={model} />
                ))}
              </div>
            ) : (
              <EmptyState
                title="Zatím zde nejsou další modely"
                description="Až do knihovny přijdou další modely, objeví se zde."
                action={
                  <ButtonLink href="/explore" variant="secondary" size="sm">
                    Prohledat knihovnu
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