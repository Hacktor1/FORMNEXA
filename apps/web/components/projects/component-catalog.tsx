"use client";

import { useState } from "react";
import type { Placement } from "../../lib/api";

const words = (cs: boolean) =>
  cs
    ? {
        unknown: "Neznámý stav",
        active: "Ve výrobě",
        nrnd: "Nedoporučeno pro nové návrhy",
        obsolete: "Výroba ukončena",
      }
    : {
        unknown: "Unknown status",
        active: "Active",
        nrnd: "Not recommended for new designs",
        obsolete: "Obsolete",
      };
const fields = (cs: boolean) =>
  [
    ["description", cs ? "Popis součástky" : "Component description", 300],
    ["specs", cs ? "Parametry" : "Specifications", 300],
    ["substitute", cs ? "Možná náhrada" : "Possible substitute", 100],
    ["datasheet", cs ? "Technický list (HTTPS)" : "Datasheet (HTTPS)", 500],
  ] as const;
export function CatalogFields({
  row,
  i,
  cs,
}: {
  row?: Placement;
  i: number;
  cs: boolean;
}) {
  return (
    <details className="min-w-0 sm:col-span-2">
      <summary className="cursor-pointer py-2 text-accent-strong">
        {cs ? "Katalogové údaje" : "Catalog details"}
      </summary>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {fields(cs).map(([key, label, length]) => (
          <label key={key}>
            {label}
            <input
              className="mt-1 block w-full rounded border border-border bg-surface-2 p-2"
              maxLength={length}
              defaultValue={row?.[key]}
              name={key + i}
            />
          </label>
        ))}
        <label>
          {cs ? "Životní cyklus" : "Lifecycle"}
          <select
            name={"lifecycle" + i}
            defaultValue={row?.lifecycle ?? "unknown"}
            className="mt-1 block w-full rounded border border-border bg-surface-2 p-2"
          >
            {Object.entries(words(cs)).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>
    </details>
  );
}

export function ComponentCatalog({
  parts,
  cs,
}: {
  parts: Placement[];
  cs: boolean;
}) {
  const [query, setQuery] = useState("");
  const records = new Map<
    string,
    { part: Placement; refs: string[]; fitted: number; dnp: number }
  >();
  for (const part of parts) {
    const key = JSON.stringify([part.manufacturer, part.part]).toLowerCase();
    const group = records.get(key) ?? { part, refs: [], fitted: 0, dnp: 0 };
    group.refs.push(part.references);
    group[part.dnp ? "dnp" : "fitted"] += part.quantity;
    records.set(key, group);
  }
  const results = Array.from(records.values()).filter(({ part, refs }) =>
    [
      part.part,
      part.manufacturer,
      part.description,
      part.specs,
      part.substitute,
      ...refs,
    ]
      .join(" ")
      .toLowerCase()
      .includes(query.toLowerCase().trim()),
  );
  return (
    <details className="mt-3 border-t border-border pt-3">
      <summary className="cursor-pointer font-medium text-accent-strong">
        {cs ? "Katalog součástek" : "Component catalog"} · {records.size}
      </summary>
      <p className="my-2 text-muted">
        {cs
          ? "Údaje autora pro tuto revizi. Kompatibilitu náhrad ověřte."
          : "Creator data for this revision. Check substitute compatibility."}
      </p>
      <input
        type="search"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        aria-label={cs ? "Hledat součástky" : "Find components"}
        placeholder={
          cs ? "Díl, výrobce, pozice…" : "Part, manufacturer, reference…"
        }
        className="w-full rounded border border-border bg-surface-2 p-3"
      />
      {!results.length && (
        <p role="status">{cs ? "Bez výsledků" : "No results"}</p>
      )}
      {results.map(({ part, refs, fitted, dnp }) => (
        <article
          key={refs[0]}
          className="my-3 rounded-lg border border-border p-3"
        >
          <h5 className="font-semibold">
            {part.part} · {part.manufacturer}
          </h5>
          <p className="text-muted">{words(cs)[part.lifecycle ?? "unknown"]}</p>
          <p>
            {refs.join(", ")} · {cs ? "Osadit" : "Fitted"} {fitted} · DNP {dnp}
          </p>
          {part.description && <p>{part.description}</p>}
          {part.specs && <p>{part.specs}</p>}
          {part.substitute && (
            <p>
              {cs ? "Možná náhrada" : "Possible substitute"} · {part.substitute}
            </p>
          )}
          {part.datasheet?.startsWith("https://") && (
            <a
              className="underline text-accent-strong"
              href={part.datasheet}
              target="_blank"
              rel="noopener noreferrer nofollow"
            >
              {cs ? "Technický list" : "Datasheet"} ↗
            </a>
          )}
        </article>
      ))}
    </details>
  );
}
