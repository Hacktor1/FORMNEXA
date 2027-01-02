import Link from "next/link";
import { apiRequest } from "../../lib/api";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { Icon } from "../ui/icon";

export type LearnParams = Record<string, string | string[] | undefined>;
const levels = {
  beginner: ["Beginner", "Začátečník"],
  intermediate: ["Intermediate", "Středně pokročilý"],
  advanced: ["Advanced", "Pokročilý"],
};
type Item = {
  title: string;
  slug: string;
  version: number;
  creator: string;
  minutes: number;
  steps: number;
  level: keyof typeof levels;
  tools: string[];
  safety: boolean;
  revision: string;
  mismatch: boolean;
};
const field =
  "mt-1 block w-full min-w-0 rounded-lg border border-border bg-surface p-2.5 text-foreground";
export async function LearnPage({
  locale,
  params,
}: {
  locale: Locale;
  params: LearnParams;
}) {
  const cs = locale === "cs";
  const base = localizedPath("/learn", locale);
  const q = typeof params.q === "string" ? params.q.trim().slice(0, 100) : "";
  const level =
    typeof params.level === "string" && Object.hasOwn(levels, params.level)
      ? params.level
      : "";
  const page =
    typeof params.page === "string" && /^[1-9]\d{0,4}$/.test(params.page)
      ? Math.min(83334, +params.page)
      : 1;
  const filter = new URLSearchParams({
    q,
    level,
    offset: String((page - 1) * 12),
  });
  const result = await apiRequest<{ items: Item[]; more: boolean }>(
    "/api/projects/guides/search?" + filter,
  ).catch(() => null);
  const href = (p: number) =>
    base + "?" + new URLSearchParams({ q, level, page: String(p) });
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="flex items-center gap-3">
        <Icon name="book" className="size-7 text-accent-strong" />
        <h1 className="text-h2">{cs ? "Návody" : "Learn"}</h1>
      </div>
      <p className="mt-2 max-w-2xl text-muted">
        {cs
          ? "Postupy od autorů aktuálních veřejných vydání. Časy jsou odhady autorů. Bezpečnostní poznámky nejsou nezávisle ověřené."
          : "Build guides from current public releases. Times are creator estimates. Safety notes have not been independently verified."}
      </p>
      <form
        action={base}
        className="my-6 grid grid-cols-1 items-end gap-3 text-sm sm:grid-cols-[1fr_1fr_auto_auto]"
      >
        <label>
          {cs ? "Název projektu" : "Project title"}
          <input
            className={field}
            type="search"
            name="q"
            defaultValue={q}
            maxLength={100}
          />
        </label>
        <label>
          {cs ? "Obtížnost" : "Skill level"}
          <select className={field} name="level" defaultValue={level}>
            <option value="">{cs ? "Všechny úrovně" : "All levels"}</option>
            {Object.entries(levels).map(([k, v]) => (
              <option key={k} value={k}>
                {v[+cs]}
              </option>
            ))}
          </select>
        </label>
        <button className="rounded-lg bg-accent px-4 py-2.5 font-medium text-bg">
          {cs ? "Najít návod" : "Find guides"}
        </button>
        <Link href={base} className="p-2 text-accent-strong hover:underline">
          {cs ? "Zrušit filtry" : "Clear filters"}
        </Link>
      </form>
      {!result ? (
        <p role="alert">
          {cs ? "Návody se nepodařilo načíst." : "Could not load guides."}
        </p>
      ) : (
        <>
          {!result.items.length && (
            <p className="rounded-xl border border-border p-5 text-muted">
              {cs
                ? "Na této stránce nejsou žádné odpovídající návody."
                : "No matching guides on this page."}
            </p>
          )}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {result.items.map((g) => (
              <article
                key={g.slug}
                className="flex min-w-0 flex-col gap-3 rounded-xl border border-border bg-surface p-5 text-sm [overflow-wrap:anywhere] motion-safe:transition-colors hover:border-accent"
              >
                <p className="font-medium text-accent-strong">
                  {levels[g.level][+cs]} · {g.minutes} min ·{" "}
                  {cs ? "Kroky" : "Steps"} {g.steps}
                </p>
                <div>
                  <h2 className="text-h3">{g.title}</h2>
                  <p className="text-muted">
                    {g.creator} · v{g.version} {g.revision && "· " + g.revision}
                  </p>
                </div>
                {g.mismatch && (
                  <strong className="text-warning">
                    {cs
                      ? "Revize návodu neodpovídá desce."
                      : "Guide revision does not match the board."}
                  </strong>
                )}
                <p>
                  {cs ? "Nástroje" : "Tools"} ·{" "}
                  {g.tools.join(" · ") || (cs ? "neuvedeny" : "unspecified")}
                </p>
                <p className="text-muted">
                  {cs ? "Bezpečnostní poznámky" : "Safety notes"} ·{" "}
                  {g.safety
                    ? cs
                      ? "od autora"
                      : "provided by creator"
                    : cs
                      ? "neuvedeny"
                      : "none provided"}
                </p>
                <a
                  className="mt-auto flex items-center justify-between gap-2 rounded border-t border-border pt-3 font-medium text-accent-strong hover:underline focus-visible:outline-accent"
                  href={
                    localizedPath("/projects/" + g.slug, locale) +
                    "#guide-v" +
                    g.version
                  }
                >
                  {cs ? "Otevřít návod" : "Open guide"} · v{g.version}
                  <span className="sr-only">{g.title}</span>
                  <Icon name="arrow-right" className="size-4" />
                </a>
              </article>
            ))}
          </div>
          {(page > 1 || result.more) && (
            <nav
              className="mt-5 flex gap-4 text-accent-strong"
              aria-label={cs ? "Stránky návodů" : "Guide pages"}
            >
              {page > 1 && (
                <Link href={href(page - 1)}>
                  {cs ? "Předchozí" : "Previous"}
                </Link>
              )}
              <span>{page}</span>
              {result.more && page < 83334 && (
                <Link href={href(page + 1)}>{cs ? "Další" : "Next"}</Link>
              )}
            </nav>
          )}
        </>
      )}
    </div>
  );
}
