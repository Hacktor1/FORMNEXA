"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import type { ProjectRelease } from "../../lib/api";
import { clientApiRequest } from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";
import { Button } from "../ui/button";

export function ReleaseControls({ slug, entry, latest, locale }: {
  slug: string; entry: ProjectRelease; latest: number; locale: Locale;
}) {
  const t = getT(locale);
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const path = `/api/projects/me/${encodeURIComponent(slug)}/releases/${entry.number}`;

  async function submit(form?: HTMLFormElement) {
    if (!form && !window.confirm(t("revision.confirm"))) return;
    setBusy(true);
    setNotice("");
    try {
      if (form) {
        const data = new FormData(form);
        await clientApiRequest(path + "/notice", { method: "PATCH", body: {
          note: data.get("note"), deprecated: data.has("deprecated"),
        } });
        setNotice(t("revision.saved"));
        router.refresh();
      } else {
        await clientApiRequest(path + "/restore?expected=" + latest, { method: "POST" });
        window.location.reload();
      }
    } catch {
      setNotice(t("revision.error"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="grid gap-3 border-t border-border pt-4" onSubmit={(event) => {
      event.preventDefault();
      void submit(event.currentTarget);
    }}>
      <label className="grid gap-2">{t("revision.note")}
        <textarea name="note" maxLength={500} defaultValue={entry.note} className="rounded-md border border-border bg-bg p-2" />
      </label>
      <label className="flex items-center gap-2"><input name="deprecated" type="checkbox" defaultChecked={entry.deprecated} />
        {t("revision.mark")}
      </label>
      <div className="flex flex-wrap gap-2">
        <Button size="sm" type="submit" disabled={busy}>{t("revision.save")}</Button>
        {entry.number < latest && !entry.deprecated && entry.files.every((file) => file.download_url) &&
          <Button size="sm" type="button" disabled={busy} onClick={() => submit()}>{t("revision.restore")}</Button>}
      </div>
      {notice && <p className="text-sm" role="status">{notice}</p>}
    </form>
  );
}
