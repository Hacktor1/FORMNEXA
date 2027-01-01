"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import type { ProjectAsset, ProjectRelease } from "../../lib/api";
import { clientApiRequest } from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";
import { Button } from "../ui/button";
import { Icon } from "../ui/icon";

export function ImportFiles({ locale, slug, source, assets }: {
  locale: Locale; slug: string; source: ProjectRelease; assets: ProjectAsset[];
}) {
  const t = getT(locale);
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  async function copy(index: number) {
    setBusy(true);
    setNotice("");
    try {
      await clientApiRequest(`/api/projects/me/${encodeURIComponent(slug)}/inherit/${index}`, { method: "POST" });
      setNotice(t("archive.copied"));
      router.refresh();
    } catch {
      setNotice(t("archive.failed"));
    } finally {
      setBusy(false);
    }
  }
  if (!source.can_fork || !source.files.some((file) => file.download_url)) return null;
  return (
    <section className="my-5 rounded-xl border border-border bg-surface p-5" aria-labelledby="source-files">
      <h2 id="source-files" className="text-h3">{t("archive.source")} · v{source.number}</h2>
      <p className="my-3 text-sm text-muted">{source.license?.name} · {t("archive.note")}</p>
      {source.files.map((file, index) => file.download_url && (
        <div key={index} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
          <a href={file.download_url} className="break-all text-accent-strong hover:underline">{file.filename}</a>
          {assets.some((a) => a.sha256 === file.sha256) ? <span role="status">{t("archive.present")}</span> :
            <Button size="sm" disabled={busy} onClick={() => copy(index)}>
              <Icon name="plus" />{t("archive.copy")}
            </Button>}
        </div>
      ))}
      <p role="status" className="text-sm text-muted">{notice}</p>
    </section>
  );
}
