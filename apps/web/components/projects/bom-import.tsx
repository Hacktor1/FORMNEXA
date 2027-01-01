"use client";
import { useState } from "react";
import { columns, csv, mapParts, unmapped } from "../../lib/bom-csv";
import type { Placement } from "../../lib/api";

export function BomImport({
  cs,
  apply,
}: {
  cs: boolean;
  apply: (parts: Placement[]) => void;
}) {
  const [table, setTable] = useState<ReturnType<typeof csv>>();
  const [mapping, setMapping] = useState(unmapped);
  const [reading, setReading] = useState(false);
  const [error, setError] = useState(false);
  const [done, setDone] = useState(false);
  const labels = cs
    ? ["Pozice", "Označení dílu", "Počet kusů", "Neosazovat (DNP)", "Výrobce"]
    : [
        "References",
        "Part number",
        "Quantity",
        "Do not populate (DNP)",
        "Manufacturer",
      ];
  let preview: Placement[] = [];
  let invalid = "";
  if (table) {
    try {
      preview = mapParts(table.rows, mapping);
    } catch (e) {
      invalid = e instanceof Error ? e.message : "mapping";
    }
  }
  return (
    <details className="my-4 rounded-lg border border-border bg-surface-2 p-3 text-sm">
      <summary className="cursor-pointer text-accent-strong">
        {cs ? "Importovat CSV" : "Import CSV"}
      </summary>
      <p className="my-3 text-muted">
        {cs
          ? "KiCad nebo Fusion · UTF-8, čárka nebo středník, nejvýše 100 řádků a 256 KiB. Prázdný příznak DNP znamená osadit. Soubor zůstává v prohlížeči."
          : "KiCad or Fusion · UTF-8, comma or semicolon, up to 100 rows and 256 KiB. Blank DNP means fitted. File stays in this browser."}
      </p>
      <input
        className="block w-full min-w-0"
        type="file"
        accept=".csv,text/csv"
        disabled={reading}
        aria-label={cs ? "Soubor CSV" : "CSV file"}
        onChange={async (e) => {
          const file = e.currentTarget.files?.[0];
          e.currentTarget.value = "";
          setDone(false);
          setError(false);
          setMapping(unmapped);
          setTable(undefined);
          if (!file) return;
          setReading(true);
          try {
            if (file.size > 262144 || !file.name.toLowerCase().endsWith(".csv"))
              throw Error();
            setTable(
              csv(
                new TextDecoder("utf-8", { fatal: true }).decode(
                  await file.arrayBuffer(),
                ),
              ),
            );
          } catch {
            setError(true);
          } finally {
            setReading(false);
          }
        }}
      />
      {error && (
        <p role="alert">
          {cs
            ? "Zkontrolujte formát CSV, záhlaví a velikost."
            : "Check CSV format, headers and size."}
        </p>
      )}
      {table && (
        <>
          <div className="my-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
            {columns.map((name, i) => (
              <label key={name}>
                CSV · {labels[i]}
                <select
                  className="mt-1 block w-full rounded border border-border bg-surface p-2"
                  value={mapping[name]}
                  onChange={(e) =>
                    setMapping({ ...mapping, [name]: Number(e.target.value) })
                  }
                >
                  <option value={-1}>
                    {name === "manufacturer"
                      ? cs
                        ? "Vynechat"
                        : "Skip"
                      : cs
                        ? "Vyberte sloupec"
                        : "Select column"}
                  </option>
                  {name === "dnp" && (
                    <option value={-2}>
                      {cs ? "Vše osadit" : "All fitted"}
                    </option>
                  )}
                  {table.headers.map((h, j) => (
                    <option key={j} value={j}>
                      {h}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          </div>
          {invalid ? (
            <p role="status">
              {invalid === "mapping"
                ? cs
                  ? "Zvolte různé sloupce a nastavení DNP."
                  : "Select distinct columns and DNP handling."
                : (cs ? "Chyba na řádku " : "Invalid row ") +
                  invalid +
                  (cs
                    ? ". Zkontrolujte díl, pozice, duplicity, množství a DNP."
                    : ". Check part, references, duplicates, quantity and DNP.")}
            </p>
          ) : (
            <>
              <ul
                className="max-h-64 overflow-auto [overflow-wrap:anywhere]"
                tabIndex={0}
                aria-label={cs ? "Náhled importu" : "Import preview"}
              >
                {preview.map((p) => (
                  <li
                    key={p.references}
                    className="border-t border-border py-2"
                  >
                    {p.references} · {p.part} · {p.manufacturer} · {p.quantity}{" "}
                    × {p.dnp ? "DNP" : cs ? "osadit" : "fitted"}
                  </li>
                ))}
              </ul>
              <button
                type="button"
                className="my-2 rounded border border-accent p-3 text-accent-strong"
                onClick={() => {
                  apply(preview);
                  setDone(true);
                  setTable(undefined);
                }}
              >
                {cs ? "Nahradit řádky ve formuláři" : "Replace rows in form"}
              </button>
            </>
          )}
        </>
      )}
      {done && (
        <p role="status">
          {cs
            ? "Řádky vloženy. Zkontrolujte revizi a uložte elektroniku."
            : "Rows applied. Verify the revision and save electronics."}
        </p>
      )}
    </details>
  );
}
