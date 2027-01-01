"use client";
import { ComponentCatalog, CatalogFields } from "./component-catalog";
import { BomImport } from "./bom-import";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, type Hardware, type ProjectDetail } from "../../lib/api";
import { clientApiRequest } from "../../lib/client-api";
import type { Locale } from "../../lib/i18n/types";
import { Icon } from "../ui/icon";

const input =
  "mt-1 w-full min-w-0 rounded-md border border-border bg-surface-2 p-2 focus-visible:outline-accent";
const button =
  "rounded-md border border-border px-3 py-2 text-sm motion-safe:transition-colors hover:border-accent focus-visible:outline-accent";

export function Board({
  data,
  locale,
}: {
  data?: Hardware | null;
  locale: Locale;
}) {
  if (!data) return null;
  const cs = locale === "cs";
  return (
    <section className="my-4 min-w-0 rounded-xl border border-border bg-surface p-4 text-sm [overflow-wrap:anywhere]">
      <h3 className="flex items-center gap-2 font-semibold">
        <Icon name="grid" className="size-4 shrink-0 text-accent-strong" />
        {cs ? "Revize desky" : "Board revision"} · {data.revision}
      </h3>
      {data.pcb && <p className="mt-3">PCB · {data.pcb}</p>}
      {data.target && (
        <p>
          {cs ? "Cílová platforma" : "Target"} · {data.target}
        </p>
      )}
      {data.firmware && <p>Firmware · {data.firmware}</p>}
      {(data.firmware || data.firmware_revision) && <p>{cs ? "Revize pro firmware" : "Firmware board revision"} · {data.firmware_revision || (cs ? "neuvedena" : "unspecified")} {data.firmware_revision !== data.revision && <strong className="text-warning">{cs ? "Ověřte kompatibilitu." : "Check compatibility."}</strong>}</p>}
      {data.parts.length > 0 && (
        <>
          <h4 className="my-3 font-medium text-muted">
            {cs ? "Kusovník" : "Bill of materials"}
          </h4>
          <ul>
            {data.parts.map((row) => (
              <li
                key={row.references}
                className="flex flex-wrap items-center justify-between gap-2 border-t border-border py-3"
              >
                <div className="min-w-0">
                  <p className="font-mono text-accent-strong">
                    {row.references}
                  </p>
                  <p>
                    {row.part}
                    {row.manufacturer && " · " + row.manufacturer}
                  </p>
                </div>
                <span className="tabular-nums">
                  {row.quantity} ×{" "}
                  {row.dnp && (
                    <strong className="text-warning">
                      {cs ? "Neosazovat" : "Do not populate"}
                    </strong>
                  )}
                </span>
              </li>
            ))}
          </ul>
          <ComponentCatalog parts={data.parts} cs={cs} />
        </>
      )}
      {data.documentation && (
        <>
          <h4 className="mt-3 text-muted">
            {cs ? "Dokumentace" : "Documentation"}
          </h4>
          <p className="whitespace-pre-wrap">{data.documentation}</p>
        </>
      )}
    </section>
  );
}

type EditorProps = { project: ProjectDetail; locale: Locale };
export function BoardEditor({ project, locale }: EditorProps) {
  const cs = locale === "cs";
  const [saved, setSaved] = useState(false);
  return (
    <details className="my-5 rounded-xl border border-border bg-surface p-5 text-sm">
      <summary className="cursor-pointer font-medium">
        {cs ? "Elektronika a kusovník" : "Electronics and BOM"}
      </summary>
      <BoardFields
        project={project}
        locale={locale}
        key={JSON.stringify(project.hardware)}
        setSaved={setSaved}
      />
      {saved && (
        <p role="status" className="mt-3 text-success">
          {cs ? "Změny uloženy" : "Changes saved"}
        </p>
      )}
    </details>
  );
}
function BoardFields({
  setSaved,
  project,
  locale,
}: {
  project: ProjectDetail;
  locale: Locale;
  setSaved: (value: boolean) => void;
}) {
  const cs = locale === "cs";
  const router = useRouter();
  const board = project.hardware;
  const [rows, setRows] = useState(() => board?.parts.map((_, i) => i) ?? []);
  const [next, setNext] = useState(rows.length);
  const [imported, setImported] = useState<
    Record<number, Hardware["parts"][number]>
  >({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const published =
    project.status === "published" && project.visibility === "public";
  const invalid = cs
    ? "Zkontrolujte revizi a cílovou platformu firmwaru. Každá pozice musí být jedinečná a počet pozic musí odpovídat množství. U stejného dílu použijte shodné údaje a odkazy HTTPS bez přihlašovacích údajů."
    : "Check revision and firmware target. Each reference must be unique and the reference count must match the quantity. Use consistent part details and HTTPS links without credentials.";
  async function save(hardware: Hardware | null) {
    if (busy) return;
    if (
      !hardware &&
      !confirm(
        cs
          ? "Odebrat elektroniku z aktuálního projektu? Historie zůstane zachována."
          : "Remove hardware from the current project? Release history will remain.",
      )
    )
      return;
    setBusy(true);
    setSaved(false);
    setError("");
    try {
      await clientApiRequest(
        "/api/projects/me/" + encodeURIComponent(project.slug),
        { method: "PATCH", body: { hardware } },
      );
      setSaved(true);
      router.refresh();
    } catch (e) {
      setError(
        e instanceof ApiError && e.status === 422
          ? invalid
          : cs
            ? "Uložení se nezdařilo. Zkontrolujte přihlášení a zkuste to znovu."
            : "Could not save. Check your session and retry.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <p className="my-4 text-muted">
        {cs
          ? "Zadejte označení desky a firmwaru jako text. Soubory se zde nenahrávají."
          : "Enter PCB and firmware identifiers as text. This form does not upload files."}
      </p>
      <form
        onChange={() => {
          setSaved(false);
          setError("");
        }}
        onSubmit={(event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          const value = (key: string) => String(form.get(key) ?? "");
          const parts = rows.map((i) => ({
            references: value("ref" + i),
            part: value("part" + i),
            quantity: Number(value("qty" + i)),
            manufacturer: value("maker" + i),
            dnp: form.has("dnp" + i),
            description: value("description" + i),
            specs: value("specs" + i),
            substitute: value("substitute" + i),
            datasheet: value("datasheet" + i),
            lifecycle: value("lifecycle" + i) as
              "unknown" | "active" | "nrnd" | "obsolete",
          }));
          void save({
            revision: value("revision"),
            pcb: value("pcb"),
            target: value("target"),
            firmware_revision: value("firmware_revision"),
            firmware: value("firmware"),
            documentation: value("documentation"),
            parts,
          });
        }}
      >
        <fieldset disabled={busy} className="grid min-w-0 gap-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {(
              [
                ["revision", cs ? "Revize desky" : "Board revision", 64],
                ["pcb", "PCB", 160],
                ["target", cs ? "Cílová platforma" : "Target", 100],
                ["firmware", "Firmware", 160],
                ["firmware_revision", cs ? "Revize pro firmware" : "Firmware board revision", 64],
              ] as const
            ).map(([name, label, max]) => (
              <label key={name}>
                {label}
                <input
                  className={input}
                  required={name === "revision"}
                  name={name}
                  defaultValue={board?.[name]}
                  maxLength={max}
                />
              </label>
            ))}
          </div>
          <label>
            {cs ? "Dokumentace" : "Documentation"}
            <textarea
              className={input}
              rows={4}
              name="documentation"
              maxLength={6000}
              defaultValue={board?.documentation}
            />
          </label>
          <p className="text-muted">
            {cs
              ? "Pozice oddělte čárkou, například R1, R2 pro dva kusy."
              : "Separate references with commas, e.g. R1, R2 for two units."}
          </p>
          <BomImport
            cs={cs}
            apply={(parts) => {
              const ids = parts.map((_, i) => next + i);
              setImported(Object.fromEntries(parts.map((p, i) => [ids[i], p])));
              setRows(ids);
              setNext(next + parts.length);
              setSaved(false);
              setError("");
            }}
          />
          {rows.map((i, index) => {
            const row = imported[i] ?? board?.parts[i];
            return (
              <fieldset
                key={i}
                className="grid min-w-0 grid-cols-1 gap-3 rounded-lg border border-border p-3 sm:grid-cols-2"
              >
                <legend className="px-2 text-accent-strong">
                  {cs ? "Součástka" : "Component"} {index + 1}
                </legend>
                <label>
                  {cs ? "Pozice" : "References"}
                  <input
                    className={input}
                    name={"ref" + i}
                    defaultValue={row?.references}
                    required
                    maxLength={240}
                  />
                </label>
                <label>
                  {cs ? "Počet kusů" : "Quantity"}
                  <input
                    className={input}
                    name={"qty" + i}
                    type="number"
                    defaultValue={row?.quantity ?? 1}
                    required
                    min={1}
                    max={10000}
                  />
                </label>
                <label>
                  {cs ? "Označení dílu" : "Part number"}
                  <input
                    className={input}
                    name={"part" + i}
                    defaultValue={row?.part}
                    required
                    maxLength={100}
                  />
                </label>
                <label>
                  {cs ? "Výrobce" : "Manufacturer"}
                  <input
                    className={input}
                    name={"maker" + i}
                    defaultValue={row?.manufacturer}
                    maxLength={100}
                  />
                </label>
                <CatalogFields row={row} i={i} cs={cs} />
                <label className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    name={"dnp" + i}
                    defaultChecked={row?.dnp}
                  />
                  {cs ? "Neosazovat" : "Do not populate"} (DNP)
                </label>
                <button
                  type="button"
                  className={button}
                  onClick={() => {
                    setRows(rows.filter((n) => n !== i));
                    setSaved(false);
                  }}
                >
                  {cs ? "Odebrat řádek" : "Remove row"}
                </button>
              </fieldset>
            );
          })}
          <button
            type="button"
            className={button}
            disabled={rows.length >= 100}
            onClick={() => {
              setRows([...rows, next]);
              setNext(next + 1);
              setSaved(false);
            }}
          >
            + {cs ? "Přidat součástku" : "Add component"}
          </button>
          {published && (
            <p className="text-warning">
              {cs
                ? "Změny budou zveřejněny jako nové vydání."
                : "Changes will be published as a new release."}
            </p>
          )}
          <div className="flex flex-wrap gap-3">
            <button className={button + " text-accent-strong"}>
              {cs ? "Uložit elektroniku" : "Save electronics"}
            </button>
            {board && (
              <button
                type="button"
                className={button}
                onClick={() => void save(null)}
              >
                {cs ? "Odebrat elektroniku" : "Remove electronics"}
              </button>
            )}
          </div>
        </fieldset>
        {error && (
          <p className="mt-3 text-danger" role="alert">
            {error}
          </p>
        )}
      </form>
    </>
  );
}
