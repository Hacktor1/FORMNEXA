"use client";

import { useState } from "react";
import type { ProjectRelease } from "../../lib/api";
import { releaseChanges } from "../../lib/release-changes";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";
import { Icon } from "../ui/icon";

export function CompareReleases({ entries, locale }: { entries: ProjectRelease[]; locale: Locale }) {
  const t = getT(locale);
  const [from, setFrom] = useState(entries[1].number);
  const [to, setTo] = useState(entries[0].number);
  const older = entries.find((v) => v.number === from) ?? entries[1];
  const newer = entries.find((v) => v.number === to) ?? entries[0];
  const changes = releaseChanges(older.files, newer.files);
  const cs = locale === "cs";
  const a = older.hardware, b = newer.hardware;
  const fields = [
    [cs ? "Revize desky" : "Board revision", a?.revision, b?.revision],
    ["PCB", a?.pcb, b?.pcb],
    ["Firmware", a?.firmware, b?.firmware],
    [cs ? "Cílová platforma" : "Target", a?.target, b?.target],
    [cs ? "Revize pro firmware" : "Firmware board revision", a?.firmware_revision, b?.firmware_revision],
    [cs ? "Revize pro návod" : "Guide board revision", older.guide?.revision, newer.guide?.revision],
  ].filter(([, left, right]) => (left || "") !== (right || ""));
  const sections = [
    [cs ? "Kusovník" : "Bill of materials", a?.parts ?? [], b?.parts ?? []],
    [cs ? "Dokumentace" : "Documentation", a?.documentation ?? "", b?.documentation ?? ""],
    [cs ? "Návod k sestavení" : "Build guide", older.guide ?? null, newer.guide ?? null],
  ] as const;
  const changed = sections.filter(([, left, right]) => JSON.stringify(left) !== JSON.stringify(right));
  const needsReview = fields.length + changed.length > 0 || (changes.length > 0 && (a || b || older.guide || newer.guide));
  return (
    <details className="rounded-lg border border-border bg-surface-2 p-4 text-sm">
      <summary className="cursor-pointer font-medium">
        <Icon name="fork" className="mx-2 inline h-4 w-4" />{t("compare.title")}
      </summary>
      <div className="my-4 grid grid-cols-2 gap-3">
        {[older, newer].map((entry, i) => (
          <label key={i} className="grid min-w-0 gap-1 text-xs text-muted">
            {t(i ? "compare.to" : "compare.from")}
            <select className="min-w-0 rounded-md border border-border bg-bg p-2 text-sm text-foreground"
              value={entry.number} onChange={(event) => (i ? setTo : setFrom)(Number(event.target.value))}>
              {entries.map((v) => <option key={v.number} value={v.number}>v{v.number} · {v.title}</option>)}
            </select>
          </label>
        ))}
      </div>
      <div aria-live="polite">
        {from !== to && needsReview && (
          <section className="mb-4 space-y-2 border-l-2 border-accent pl-3 [overflow-wrap:anywhere]">
            <h4 className="font-medium">{cs ? "Znovu ověřte kompatibilitu" : "Recheck compatibility"} · v{older.number} → v{newer.number}</h4>
            {fields.map(([label, left, right]) => (
              <p key={label}>{label} · {left || "—"} → {right || "—"}</p>
            ))}
            {changed.length > 0 && <p>{cs ? "Změněné části" : "Changed sections"} · {changed.map(([label]) => label).join(", ")}</p>}
            <p className="text-muted">{cs ? "Porovnejte osazení, cílovou desku a postup před sestavením." : "Check placement, target board and instructions before assembly."}</p>
          </section>
        )}
        {from === to ? t("compare.choose") : changes.length === 0 ? t("compare.same") : (
          <ul className="divide-y divide-border">
            {changes.map((change, i) => (
              <li key={i} className="break-all py-2">
                <span className="mr-2 text-accent-strong">
                  {t(change.kind === "added" ? "compare.added" : change.kind === "removed" ? "compare.removed" : "compare.changed")}
                </span>
                {change.before?.filename ?? change.after?.filename}
                <details className="mt-1 text-xs text-muted">
                  <summary className="cursor-pointer">SHA-256</summary>
                  {change.before && <p>v{older.number} · {change.before.size} B · {change.before.sha256}</p>}
                  {change.after && <p>v{newer.number} · {change.after.size} B · {change.after.sha256}</p>}
                </details>
              </li>
            ))}
          </ul>
        )}
      </div>
    </details>
  );
}
