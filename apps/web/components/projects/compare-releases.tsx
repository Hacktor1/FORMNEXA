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
