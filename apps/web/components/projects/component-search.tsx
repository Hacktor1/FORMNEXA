"use client";
import { useState } from "react";
import type { Locale } from "../../lib/i18n/types";
import { localizedPath } from "../../lib/i18n/routing";
import { Icon } from "../ui/icon";
type Match = {
  title: string;
  slug: string;
  creator: string;
  license: string;
  version: number;
  revision: string;
  part: string;
  manufacturer: string;
  references: string;
  dnp: boolean;
};
const button =
  "rounded-md border border-border px-4 py-2 text-accent-strong hover:border-accent motion-safe:transition-colors disabled:opacity-50";
export function ComponentSearch({ locale }: { locale: Locale }) {
  const cs = locale === "cs";
  const [result, setResult] = useState<{
    items: Match[];
    more: boolean;
    offset: number;
    q: string;
  }>();
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(false);
  async function search(q: string, offset = 0) {
    setBusy(true);
    setError(false);
    setResult(undefined);
    try {
      const response = await fetch(
        "/api/projects/components/search?" +
          new URLSearchParams({ q, offset: String(offset) }),
        { cache: "no-store" },
      );
      if (!response.ok) throw Error();
      setResult({ ...(await response.json()), offset, q });
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="mt-5 rounded-xl border border-border bg-surface p-4 text-sm">
      <summary className="cursor-pointer font-semibold">
        <Icon name="grid" className="mx-2 inline size-4 text-accent-strong" />
        {cs ? "Hledat součástky" : "Search components"}
      </summary>
      <p className="my-3 text-muted">
        {cs
          ? "Veřejné kusovníky s ověřitelnou licencí. Každá stránka prohledá až 20 projektů."
          : "Public BOMs with known licenses. Each page searches up to 20 projects."}
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void search(String(new FormData(e.currentTarget).get("part")).trim());
        }}
        className="flex flex-wrap items-end gap-2"
      >
        <label className="min-w-0 grow">
          {cs
            ? "Díl, výrobce nebo parametr"
            : "Part, manufacturer or specification"}
          <input
            required
            type="search"
            name="part"
            disabled={busy}
            minLength={2}
            maxLength={100}
            pattern=".*\S.*\S.*"
            onChange={() => {
              setResult(undefined);
              setError(false);
            }}
            className="mt-1 block w-full rounded-md border border-border bg-surface-2 p-2"
          />
        </label>
        <button className={button} disabled={busy}>
          {cs ? "Najít díl" : "Find part"}
        </button>
      </form>
      <p role="status" className="mt-2">
        {busy
          ? cs
            ? "Hledám…"
            : "Searching…"
          : error
            ? cs
              ? "Hledání selhalo. Zkuste to znovu."
              : "Search failed. Try again."
            : result &&
              (cs ? "Shody na stránce" : "Matches on page") +
                " · " +
                result.items.length}
      </p>
      {result && (
        <>
          <ul>
            {result.items.map((m, i) => (
              <li
                className="mt-2 border-t border-border py-3 [overflow-wrap:anywhere]"
                key={i}
              >
                <strong>
                  {m.manufacturer} {m.part}
                </strong>{" "}
                · {m.references} {m.dnp && "· DNP"}
                <a
                  className="block text-accent-strong hover:underline"
                  href={
                    localizedPath("/projects/" + m.slug, locale) +
                    "#v" +
                    m.version
                  }
                >
                  {m.title} · v{m.version} · {m.revision}
                </a>
                <span className="text-muted">
                  {m.creator} · {m.license}
                </span>
              </li>
            ))}
          </ul>
          <div className="flex flex-wrap gap-2">
            {result.offset > 0 && (
              <button
                className={button}
                onClick={() => search(result.q, result.offset - 20)}
              >
                {cs ? "Předchozí projekty" : "Previous projects"}
              </button>
            )}
            {result.more && (
              <button
                className={button}
                onClick={() => search(result.q, result.offset + 20)}
              >
                {cs ? "Další projekty" : "Next projects"}
              </button>
            )}
          </div>
        </>
      )}
    </details>
  );
}
