"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import type { Guide, Hardware, ProjectDetail } from "../../lib/api";
import { clientApiRequest } from "../../lib/client-api";
const levels = {
  beginner: ["Beginner", "Začátečník"],
  intermediate: ["Intermediate", "Středně pokročilý"],
  advanced: ["Advanced", "Pokročilý"],
};
const panel =
  "my-4 min-w-0 rounded-xl border border-border bg-surface p-4 text-sm [overflow-wrap:anywhere]";
const input =
  "block w-full min-w-0 rounded border border-border bg-surface-2 p-2";
const btn =
  "rounded border border-border px-3 py-2 motion-safe:transition-colors hover:border-accent disabled:opacity-50";
export function GuideView({
  guide,
  hardware,
  locale,
  version,
}: {
  guide?: Guide | null;
  hardware?: Hardware | null;
  locale: string;
  version?: number;
}) {
  if (!guide) return null;
  const cs = locale === "cs";
  const refs = new Set(
    hardware?.parts
      .filter((p) => !p.dnp)
      .flatMap((p) => p.references.toUpperCase().split(/[,;\s]+/)),
  );
  return (
    <section className={panel} key={JSON.stringify(guide)}>
      <h3 className="font-semibold">
        {cs ? "Návod k sestavení" : "Build guide"} {version && "· v" + version}
      </h3>
      <p className="my-2 text-muted">
        {levels[guide.level][+cs]} ·{" "}
        {guide.steps.reduce((n, s) => n + s.minutes, 0)} min{" "}
        {guide.revision && "· " + guide.revision}
      </p>
      {guide.revision && guide.revision !== hardware?.revision && (
        <strong className="text-warning">
          {cs
            ? "Revize návodu neodpovídá desce."
            : "Guide revision does not match the board."}
        </strong>
      )}
      <ol>
        {guide.steps.map((s, i) => (
          <li
            key={i}
            className="space-y-2 border-t border-border py-3 whitespace-pre-wrap"
          >
            <label className="flex cursor-pointer items-center gap-2 font-medium has-checked:text-muted">
              <input type="checkbox" className="size-4 shrink-0" />
              {i + 1}. {s.title} · {s.minutes} min
            </label>
            {s.safety && (
              <p className="text-warning">
                {cs ? "Bezpečnost" : "Safety"} · {s.safety}
              </p>
            )}
            {s.tools && (
              <p>
                {cs ? "Nástroje" : "Tools"} · {s.tools}
              </p>
            )}
            {s.references && (
              <p>
                {cs ? "Pozice" : "References"} · {s.references}{" "}
                {s.references
                  .toUpperCase()
                  .split(/[,;\s]+/)
                  .some((r) => r && !refs.has(r)) && (
                  <strong>
                    {cs
                      ? "Zkontrolujte chybějící nebo neosazené pozice."
                      : "Check missing or unpopulated references."}
                  </strong>
                )}
              </p>
            )}
            <p>{s.text}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
export function GuideEditor({
  project,
  locale,
}: {
  project: ProjectDetail;
  locale: string;
}) {
  const cs = locale === "cs",
    router = useRouter(),
    g = project.guide;
  const [ids, setIds] = useState(() => g?.steps.map((_, i) => i) ?? [0]);
  const [busy, setBusy] = useState(false),
    [msg, setMsg] = useState("");
  async function save(guide: Guide | null) {
    setBusy(true);
    setMsg("");
    try {
      await clientApiRequest(
        "/api/projects/me/" + encodeURIComponent(project.slug),
        { method: "PATCH", body: { guide } },
      );
      setMsg(cs ? "Návod uložen." : "Guide saved.");
      router.refresh();
    } catch {
      setMsg(
        cs
          ? "Uložení se nezdařilo. Zkontrolujte kroky a přihlášení."
          : "Save failed. Check the steps and your session.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className={panel}>
      <summary className="cursor-pointer font-semibold">
        {cs ? "Návod k sestavení" : "Build guide"}
      </summary>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget),
            v = (name: string) => String(f.get(name) ?? "").trim();
          void save({
            level: v("level") as Guide["level"],
            revision: v("revision"),
            steps: ids.map((i) => ({
              title: v(i + "title"),
              text: v(i + "text"),
              tools: v(i + "tools"),
              references: v(i + "references"),
              safety: v(i + "safety"),
              minutes: Number(v(i + "minutes")),
            })),
          });
        }}
      >
        <fieldset
          disabled={busy}
          className="mt-4 grid min-w-0 grid-cols-1 gap-4"
        >
          <p className="text-muted">
            {cs
              ? "Změna zveřejněného projektu vytvoří novou verzi."
              : "Editing a published project creates a new release."}
          </p>
          <label>
            {cs ? "Obtížnost" : "Skill level"}
            <select name="level" defaultValue={g?.level} className={input}>
              {Object.entries(levels).map(([key, n]) => (
                <option key={key} value={key}>
                  {n[+cs]}
                </option>
              ))}
            </select>
          </label>
          <label>
            {cs ? "Revize pro návod" : "Guide board revision"}
            <input
              className={input}
              name="revision"
              maxLength={64}
              defaultValue={g?.revision}
            />
          </label>
          {ids.map((id, i) => (
            <fieldset
              key={id}
              className="grid min-w-0 grid-cols-1 gap-2 rounded-lg border border-border p-3"
            >
              <legend>
                {cs ? "Krok" : "Step"} {i + 1}
              </legend>
              {(
                [
                  ["title", cs ? "Název kroku" : "Step title", 100],
                  ["text", cs ? "Postup" : "Instructions", 1800],
                  ["tools", cs ? "Nástroje" : "Tools", 240],
                  ["safety", cs ? "Bezpečnost" : "Safety", 600],
                  [
                    "references",
                    cs ? "Pozice v kusovníku" : "BOM references",
                    240,
                  ],
                ] as const
              ).map(([k, label, max]) => (
                <label key={k}>
                  {label}
                  <textarea
                    className={input}
                    rows={k === "text" ? 4 : 1}
                    name={id + k}
                    maxLength={max}
                    required={k === "title" || k === "text"}
                    defaultValue={g?.steps[id]?.[k]}
                  />
                </label>
              ))}
              <label>
                {cs ? "Čas v minutách" : "Time in minutes"}
                <input
                  className={input}
                  type="number"
                  required
                  min={1}
                  max={1440}
                  name={id + "minutes"}
                  defaultValue={g?.steps[id]?.minutes ?? 5}
                />
              </label>
              <div className="flex flex-wrap gap-2">
                <button
                  className={btn}
                  type="button"
                  disabled={!i}
                  onClick={() => {
                    const a = [...ids];
                    a.splice(i, 1);
                    a.splice(i - 1, 0, id);
                    setIds(a);
                  }}
                >
                  {cs ? "Posunout výš" : "Move up"}
                </button>
                <button
                  className={btn}
                  type="button"
                  disabled={ids.length === 1}
                  onClick={() => setIds(ids.filter((x) => x !== id))}
                >
                  {cs ? "Odebrat krok" : "Remove step"}
                </button>
              </div>
            </fieldset>
          ))}
          <button
            className={btn}
            type="button"
            disabled={ids.length >= 40}
            onClick={() => setIds([...ids, Date.now()])}
          >
            {cs ? "Přidat krok" : "Add step"}
          </button>
          <button className={btn + " text-accent-strong"}>
            {cs ? "Uložit návod" : "Save guide"}
          </button>
          {g && (
            <button
              className={btn}
              type="button"
              onClick={() => {
                if (
                  confirm(
                    cs
                      ? "Odstranit návod z aktuálního projektu?"
                      : "Remove guide from the current project?",
                  )
                )
                  void save(null);
              }}
            >
              {cs ? "Odstranit návod" : "Remove guide"}
            </button>
          )}
        </fieldset>
        <p role="status">{msg}</p>
      </form>
    </details>
  );
}
