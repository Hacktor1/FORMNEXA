"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { clientApiRequest } from "../../lib/client-api";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { Icon } from "../ui/icon";

type Activity = { id: number; title: string; slug: string; version: number | null; seen: boolean };
type InboxData = { releases: boolean; discussion: boolean; items: Activity[] };

export function Inbox({ locale }: { locale: Locale }) {
  const cs = locale === "cs";
  const [data, setData] = useState<InboxData>();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [revision, refresh] = useState(0);
  useEffect(() => {
    let active = true;
    fetch("/api/inbox", { cache: "no-store" }).then(async res => {
      if (!res.ok) throw Error();
      const result = await res.json();
      if (active) setData(result);
    }).catch(() => { if (active) setFailed(true); })
      .finally(() => { if (active) setBusy(false); });
    return () => { active = false; };
  }, [revision]);

  async function save(path: string, body?: object) {
    setBusy(true);
    setFailed(false);
    try {
      await clientApiRequest("/api/inbox" + path, { method: "POST", body });
      refresh(n => n + 1);
    } catch {
      setFailed(true);
      setBusy(false);
    }
  }

  const count = data?.items.filter(item => !item.seen).length;
  return <details className="my-5 rounded-xl border border-border bg-surface p-4">
    <summary className="cursor-pointer font-medium">
      {cs ? "Oznámení" : "Notifications"}
      {!!count && <span className="ml-3 text-accent-strong">{count} {cs ? "nových" : "unread"}</span>}
    </summary>
    {failed && <p role="alert">{cs ? "Oznámení se nepodařilo aktualizovat." : "Could not update notifications."}
      <button className="ml-2 underline" onClick={() => { setFailed(false); refresh(n => n + 1); }}>{cs ? "Opakovat" : "Retry"}</button>
    </p>}
    {data && <fieldset disabled={busy} className="mt-4 space-y-3 text-sm">
      <legend className="mb-2">{cs ? "Jen ve Workspace. Vypnutím smažete oznámení daného typu." : "Workspace only. Turning a category off clears its notifications."}</legend>
      {(["releases", "discussion"] as const).map(key =>
        <label key={key} className="flex items-center gap-3">
          <input type="checkbox" className="size-5 accent-accent-strong" checked={data[key]}
            onChange={() => void save("", { releases: data.releases, discussion: data.discussion, [key]: !data[key] })}/>
          {key === "releases" ? (cs ? "Vydání sledovaných autorů" : "Releases by creators I follow")
            : (cs ? "Diskuse u mých projektů a odpovědi" : "Discussions on my projects and replies")}
        </label>)}
      {!data.items.length && <p role="status">{cs ? "Zatím žádná oznámení." : "No notifications yet."}</p>}
      {data.items.map(item => <div key={item.id} className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
        <Link className="break-all text-accent-strong hover:underline" href={localizedPath("/projects/" + item.slug, locale) + (item.version ? "" : "#thread-title")}>
          {item.title} · {item.version ? "v" + item.version : cs ? "Diskuse" : "Discussion"}
        </Link>
        {!item.seen && <button className="flex items-center gap-2 py-2 motion-safe:transition-colors hover:text-accent-strong" onClick={() => void save("/" + item.id + "/read")}>
          <Icon name="check" className="size-4"/>{cs ? "Označit jako přečtené" : "Mark as read"}
        </button>}
      </div>)}
    </fieldset>}
  </details>;
}
