import Link from "next/link";

export const dynamic = "force-dynamic";

const CATEGORY_LABELS: Record<string, string> = {
  electronics: "Elektronika",
  "mechanical-engineering": "Strojírenství",
  workshop: "Pracovna",
  "home-living": "Domácnost",
  robotics: "Robotika",
  tools: "Nástroje",
};

type Model = {
  id: number;
  slug: string;
  title: string;
  description: string | null;
  category: string | null;
};

type ModelsResponse = {
  count: number;
  query: string | null;
  category: string | null;
  models: Model[];
};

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

function modelCountLabel(count: number): string {
  if (count === 1) {
    return "1 model";
  }
  if (count >= 2 && count <= 4) {
    return `${count} modely`;
  }
  return `${count} modelů`;
}

function categoryLabel(slug: string | null): string {
  if (!slug) {
    return "Bez kategorie";
  }
  return CATEGORY_LABELS[slug] ?? slug;
}

async function fetchModels(
  apiBaseUrl: string,
  q: string | undefined,
  category: string | undefined,
) {
  const params = new URLSearchParams();
  if (q) {
    params.set("q", q);
  }
  if (category) {
    params.set("category", category);
  }
  params.set("limit", "100");

  const response = await fetch(
    `${apiBaseUrl}/api/models?${params.toString()}`,
    {
      cache: "no-store",
    },
  );
  if (!response.ok) {
    throw new Error(`API vrátilo HTTP ${response.status}`);
  }
  return (await response.json()) as ModelsResponse;
}

export default async function ExplorePage({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
  const params = await searchParams;
  const q = firstParam(params.q) ?? undefined;
  const category = firstParam(params.category) ?? undefined;
  const apiBaseUrl = process.env.API_BASE_URL ?? "http://localhost:8000";

  let data: ModelsResponse | null = null;
  let error: string | null = null;

  try {
    data = await fetchModels(apiBaseUrl, q, category);
  } catch (exc) {
    error = exc instanceof Error ? exc.message : "Neznámá chyba";
  }

  return (
    <main className="min-h-screen flex flex-col">
      <header className="border-b border-[#29313A] bg-[#0B0D10]/95">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-[#65A9FF] flex items-center justify-center text-black font-bold text-lg">
              F
            </div>
            <Link href="/" className="text-xl font-semibold tracking-tight">
              FORMNEXA
            </Link>
          </div>
          <Link
            href="/#home"
            className="text-sm text-[#98A3AF] hover:text-[#65A9FF] transition-colors"
          >
            ← Domů
          </Link>
        </div>
      </header>

      <section className="max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-10 sm:py-14">
        <h1 className="text-3xl sm:text-4xl font-bold tracking-tight">
          Prohledávat modely
        </h1>
        <p className="mt-2 text-[#98A3AF] max-w-2xl">
          Hledejte podle slug, názvu nebo popisu. Můžete přidat i filtr
          kategorie.
        </p>

        <form action="/explore" method="get" className="mt-6 max-w-2xl">
          {category ? (
            <input type="hidden" name="category" value={category} />
          ) : null}
          <label htmlFor="explore-search" className="sr-only">
            Hledat model
          </label>
          <div className="flex items-center gap-3 bg-[#171C22] border border-[#29313A] rounded-xl px-4 py-3 focus-within:border-[#65A9FF] focus-within:ring-2 focus-within:ring-[#65A9FF]/20 transition-all">
            <svg
              className="w-5 h-5 text-[#98A3AF] shrink-0"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="7" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
            <input
              id="explore-search"
              name="q"
              type="text"
              defaultValue={q ?? ""}
              placeholder="Hledejte model…"
              className="w-full bg-transparent outline-none text-sm placeholder:text-[#98A3AF]"
            />
            <button
              type="submit"
              className="bg-[#65A9FF] hover:bg-[#7fa3ff] text-black font-medium rounded-lg px-5 py-2.5 text-sm transition-colors"
            >
              Hledat
            </button>
          </div>
        </form>

        {category ? (
          <p className="mt-3 text-sm text-[#98A3AF]">
            Filtr:{" "}
            <span className="text-[#F1F4F7]">{categoryLabel(category)}</span>{" "}
            <Link href="/explore" className="text-[#65A9FF] hover:underline">
              Zrušit filtr
            </Link>
          </p>
        ) : null}

        {error ? (
          <div
            role="alert"
            className="mt-8 max-w-2xl rounded-xl border border-red-400/40 bg-red-400/10 p-4 text-sm text-red-200"
          >
            <p className="font-medium">API není dostupné.</p>
            <p className="mt-1 text-xs text-red-300/80">
              Zkontrolujte konfiguraci API a dostupnost FastAPI. Technický detail:{" "}
              {error}
            </p>
            <Link
              href="/explore"
              className="mt-3 inline-block text-[#65A9FF] hover:underline"
            >
              Načíst znovu
            </Link>
          </div>
        ) : data ? (
          <>
            <p className="mt-6 text-sm text-[#98A3AF]">
              Zobrazeno {modelCountLabel(data.models.length)}
              {data.query ? ` pro „${data.query}“` : ""}
              {data.category
                ? ` v kategorii ${categoryLabel(data.category)}`
                : ""}
              .
            </p>

            {data.models.length === 0 ? (
              <div className="mt-6 rounded-xl border border-[#29313A] bg-[#171C22] p-6 text-center">
                <p className="text-sm text-[#F1F4F7]">
                  Žádné modely neodpovídají zadání.
                </p>
                <p className="mt-1 text-xs text-[#98A3AF]">
                  Zkuste jiný výraz nebo vypněte filtr kategorie.
                </p>
                <Link
                  href="/explore"
                  className="mt-3 inline-block text-[#65A9FF] hover:underline"
                >
                  Zobrazit všechny modely
                </Link>
              </div>
            ) : (
              <ul className="mt-4 grid gap-3 sm:grid-cols-2">
                {data.models.map((model) => (
                  <li
                    key={model.id}
                    className="rounded-xl border border-[#29313A] bg-[#171C22] p-4"
                  >
                    <h2 className="font-semibold text-[#F1F4F7]">
                      {model.title}
                    </h2>
                    {model.description ? (
                      <p className="mt-1 text-sm text-[#98A3AF]">
                        {model.description}
                      </p>
                    ) : null}
                    <p className="mt-2 text-xs uppercase tracking-wider text-[#65A9FF]">
                      {categoryLabel(model.category)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </>
        ) : null}
      </section>

      <footer className="mt-auto border-t border-[#29313A]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 text-xs text-[#98A3AF]">
          © 2026 FORMNEXA — 3D Model Discovery Platform
        </div>
      </footer>
    </main>
  );
}
