"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError } from "../../lib/api";
import { clientApiRequest } from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { Button } from "../ui/button";
import { Icon } from "../ui/icon";

type Item = { kind: "model" | "project"; slug: string };
type List = { id: number; title: string; public: boolean; items: (Item & { title: string })[] };
type Props = { locale: Locale; creator?: string; item?: Item };

export function Collections({ locale, creator, item }: Props) {
  const t = getT(locale);
  const [lists, setLists] = useState<List[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [guest, setGuest] = useState(false);
  const [revision, setRevision] = useState(0);
  const base = "/api/collections";
  useEffect(() => {
    let active = true;
    const path = creator ? base + "/creator/" + encodeURIComponent(creator) : base + "/me";
    fetch(path, { cache: "no-store" }).then(async (res) => {
      if (res.status === 401) {
        if (active) setGuest(true);
        return;
      }
      if (!res.ok) throw Error();
      const data = await res.json();
      if (active) setLists(data);
    }).catch(() => { if (active) setError(getT(locale)("lists.error")); });
    return () => { active = false; };
  }, [creator, revision, locale]);

  async function mutate(action: () => Promise<unknown>) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(t(e instanceof ApiError && e.status === 403 ? "lists.profile" : "lists.error"));
    } finally {
      setBusy(false);
      setRevision((n) => n + 1);
    }
  }
  function save(id: number, target: Item, saved: boolean) {
    return clientApiRequest(`${base}/${id}/${target.kind}/${encodeURIComponent(target.slug)}?saved=${saved}`, { method: "POST" });
  }

  if (creator && !lists.length && !error) return null;
  if (guest) return <Link className="my-4 block text-sm text-accent-strong" href={localizedPath("/login", locale)}>{t("lists.login")}</Link>;
  return (
    <details className="my-5 min-w-0 rounded-xl border border-border bg-surface p-4" open={creator ? true : undefined}>
      <summary className="cursor-pointer text-sm font-medium">
        <Icon name="folder" className="mx-2 inline h-4 w-4" />
        {t(item ? "lists.save" : creator ? "lists.published" : "lists.title")}
      </summary>
      {!creator && <form className="my-4 flex flex-wrap gap-2" onSubmit={(event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const title = String(new FormData(form).get("title")).trim();
        if (!title) return;
        void mutate(async () => {
          const list = await clientApiRequest<{ id: number }>(base, { method: "POST", body: { title } });
          if (item) await save(list.id, item, true);
          form.reset();
        });
      }}>
        <input required name="title" maxLength={90} aria-label={t("lists.name")} placeholder={t("lists.name")}
          className="min-w-0 flex-1 rounded-md border border-border bg-bg p-2 text-sm" />
        <Button type="submit" size="sm" disabled={busy}>{t(item ? "lists.createSave" : "lists.create")}</Button>
      </form>}
      {error && <p role="alert" className="text-sm text-danger">{error}</p>}
      {lists.map((list) => {
        const added = list.items.some((entry) => entry.kind === item?.kind && entry.slug === item.slug);
        return <div key={list.id} className="mt-3 border-t border-border pt-3 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <strong className="break-all">{list.title}</strong>
            <span className="text-xs text-muted">{t(list.public ? "lists.public" : "lists.private")} · {list.items.length}</span>
            {item && <Button size="sm" disabled={busy} aria-pressed={added} onClick={() => mutate(() => save(list.id, item, !added))}>
              <Icon name={added ? "check" : "plus"} />{t(added ? "lists.remove" : "lists.add")}
            </Button>}
            {!creator && !item && <>
              <Button size="sm" disabled={busy} onClick={() => {
                if (!list.public && !window.confirm(t("lists.publishConfirm"))) return;
                void mutate(() => clientApiRequest(base + "/" + list.id, { method: "PATCH", body: { public: !list.public } }));
              }}>{t(list.public ? "lists.hide" : "lists.publish")}</Button>
              <Button size="sm" variant="danger" disabled={busy} onClick={() => {
                if (window.confirm(t("lists.confirm"))) void mutate(() => clientApiRequest(base + "/" + list.id, { method: "DELETE" }));
              }}>{t("lists.delete")}</Button>
            </>}
          </div>
          {!item && <ul>{list.items.map((entry) => (
            <li key={entry.kind + entry.slug} className="mt-2 flex flex-wrap items-center justify-between gap-2">
              <Link className="break-all text-accent-strong hover:underline" href={localizedPath(`/${entry.kind}s/${entry.slug}`, locale)}>{entry.title}</Link>
              {!creator && <Button size="sm" disabled={busy} onClick={() => mutate(() => save(list.id, entry, false))}>{t("lists.remove")}</Button>}
            </li>
          ))}</ul>}
        </div>;
      })}
    </details>
  );
}
