"use client";

import { useState } from "react";
import type { Locale } from "../../lib/i18n/types";

type Receipt = {
  id: number;
  kind: "project" | "model" | "comment";
  slug: string;
  status: "open" | "dismissed" | "unpublished";
  created_at: string;
};

export function ReportHistory({ locale }: { locale: Locale }) {
  const cs = locale === "cs";
  const status = cs
    ? {
        open: "Čeká na kontrolu",
        dismissed: "Uzavřeno bez zásahu",
        unpublished: "Obsah skryt",
      }
    : {
        open: "Awaiting review",
        dismissed: "Closed without action",
        unpublished: "Content hidden",
      };
  const kinds = cs
    ? { project: "Projekt", model: "Model", comment: "Komentář" }
    : { project: "Project", model: "Model", comment: "Comment" };
  const [items, setItems] = useState<Receipt[]>([]);
  const [more, setMore] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  async function load(before?: number) {
    if (busy) return;
    setBusy(true);
    setError(false);
    try {
      const result = await fetch(
        "/api/reports/me" + (before ? "?before=" + before : ""),
        { cache: "no-store" },
      );
      if (!result.ok) throw Error();
      const page = await result.json();
      setItems((prev) => (before ? [...prev, ...page.items] : page.items));
      setMore(page.more);
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <details
      className="min-w-0 rounded-2xl border border-border bg-surface p-6"
      onToggle={(event) => {
        if (event.currentTarget.open) void load();
      }}
    >
      <summary className="cursor-pointer font-medium">
        {cs ? "Moje hlášení" : "My reports"}
      </summary>
      <ul aria-busy={busy} className="mt-3 text-sm">
        {items.map((item) => (
          <li key={item.id} className="border-t border-border py-3">
            <p className="break-all">
              {kinds[item.kind]} · {item.slug}
            </p>
            <p className="text-muted">
              {new Date(item.created_at).toLocaleDateString(
                cs ? "cs-CZ" : "en-GB",
              )}{" "}
              · {status[item.status]}
            </p>
          </li>
        ))}
      </ul>
      {busy ? (
        <p role="status">{cs ? "Načítání…" : "Loading…"}</p>
      ) : error ? (
        <button onClick={() => void load()}>
          {cs ? "Zkusit znovu" : "Retry"}
        </button>
      ) : more ? (
        <button
          className="text-accent-strong"
          onClick={() => void load(items.at(-1)?.id)}
        >
          {cs ? "Starší hlášení" : "Older reports"}
        </button>
      ) : (
        !items.length && (
          <p className="text-sm text-muted">
            {cs ? "Zatím žádná hlášení." : "No reports yet."}
          </p>
        )
      )}
    </details>
  );
}
