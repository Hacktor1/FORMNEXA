"use client";
import { GuideView } from "./build-guide";
import { Board } from "./hardware";

import { CompareReleases } from "./compare-releases";
import { ReleaseControls } from "./release-controls";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { ProjectDetail } from "../../lib/api";
import { clientForkProject } from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import { formatDate } from "../../lib/i18n/format";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { Button } from "../ui/button";
import { Icon } from "../ui/icon";

function ForkButton({ slug, number, locale }: { slug: string; number: number; locale: Locale }) {
  const t = getT(locale);
  const router = useRouter();
  const [state, setState] = useState<"idle" | "busy" | "error">("idle");
  async function create() {
    setState("busy");
    try {
      const draft = await clientForkProject(slug, number);
      router.push(localizedPath(`/workspace/projects/${draft.slug}/edit`, locale));
    } catch {
      setState("error");
    }
  }
  return (
    <>
      <Button type="button" disabled={state === "busy"} onClick={create}>
        <Icon name="fork" /> {state === "busy" ? t("release.busy") : t("release.fork")}
      </Button>
      {state === "error" && (
        <p role="alert" className="mt-3 text-sm text-danger">
          {t("release.error")}{" "}
          <Link className="underline" href={localizedPath("/creator/edit", locale)}>{t("release.profile")}</Link>
        </p>
      )}
    </>
  );
}

export function ProjectReleases({ project, locale, signedIn, manage = false }: {
  project: ProjectDetail; locale: Locale; signedIn: boolean; manage?: boolean;
}) {
  const t = getT(locale);
  const { lineage = [], releases = [] } = project;
  useEffect(() => {
    function revealTarget() {
      const match = /^#(guide-)?v([1-9][0-9]*)$/.exec(window.location.hash);
      if (!match) return;
      const release = document.getElementById("v"+match[2]);
      if (!(release instanceof HTMLDetailsElement)) return;
      const target = match[1] ? document.getElementById("guide-v"+match[2]) : release.querySelector("summary");
      if (!target || !release.contains(target)) return;
      release.open = true;
      target.focus({preventScroll:true});
      (match[1] ? target : release).scrollIntoView({block:"start"});
    }
    revealTarget();
    window.addEventListener("hashchange",revealTarget);
    return () => window.removeEventListener("hashchange",revealTarget);
  }, [project.slug]);
  const guides = releases.filter(r=>r.guide);
  if (!lineage.length && !releases.length) return null;
  return (
    <section className="my-6 space-y-3 break-words" aria-label={t("release.title")}>
      {lineage.length > 0 && (
        <div className="rounded-lg border border-border bg-surface-2 p-4">
          <h2 className="text-sm font-medium">{t("release.from")}</h2>
          <ol>
            {lineage.map((source) => (
              <li key={source.slug} className="mt-2 text-sm text-muted">
                <Link className="text-accent-strong hover:underline"
                  href={localizedPath(`/projects/${source.slug}`, locale) + "#v" + source.number}>
                  {source.title} · v{source.number}
                </Link>{" "}· {source.creator.display_name} (@{source.creator.slug}) · {source.license?.name}
              </li>
            ))}
          </ol>
        </div>
      )}
      {releases.length > 0 && <h2 className="text-h3">{t("release.title")}</h2>}
      {guides.length > 0 && (
        <nav aria-label={locale==="cs"?"Návody podle vydání":"Guides by release"} className="flex flex-wrap items-center gap-2 text-sm">
          <span className="text-muted">{locale==="cs"?"Návody podle vydání":"Guides by release"}</span>
          {guides.map(r=><a key={r.number} href={"#guide-v"+r.number}
            onClick={e=>{
              if(!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey){
                const release=document.getElementById("v"+r.number);
                if(release instanceof HTMLDetailsElement)release.open=true;
              }
            }}
            className="rounded border border-border px-3 py-2 text-accent-strong hover:border-accent focus-visible:outline-accent">
            v{r.number}{r.deprecated?" · "+t("revision.old"):""}
          </a>)}
        </nav>
      )}
      {releases.length > 1 && <CompareReleases entries={releases} locale={locale} />}
      {releases.map((entry) => (
        <details className="scroll-mt-24 rounded-lg border border-border motion-safe:transition-colors hover:border-accent"
          key={entry.number} id={`v${entry.number}`}>
          <summary className="cursor-pointer rounded-lg p-4 text-sm focus-visible:outline-accent">
            <strong className="text-accent-strong">v{entry.number}</strong> · {entry.title}
            {entry.deprecated && <strong className="ml-2 text-warning">{t("revision.old")}</strong>}
            <span className="ml-2 text-xs text-muted">{formatDate(entry.released_at, locale)}</span>
          </summary>
          <div className="space-y-3 border-t border-border p-4 text-sm">
            <p>{entry.creator.display_name} · {entry.license?.name}</p>
            {entry.restored_from && <p className="text-accent-strong">{t("revision.restored")} v{entry.restored_from}</p>}
            {entry.note && <p className="whitespace-pre-line rounded-md bg-surface-2 p-3">{entry.note}</p>}
            {entry.summary && <p>{entry.summary}</p>}
            <Board data={entry.hardware} locale={locale} />
            {entry.guide && (
              <div id={"guide-v"+entry.number} tabIndex={-1} className="scroll-mt-24 rounded-xl focus-visible:outline-accent">
                <GuideView guide={entry.guide} hardware={entry.hardware} locale={locale} version={entry.number} />
              </div>
            )}
            {entry.description && <p className="whitespace-pre-wrap">{entry.description}</p>}
            {entry.files.length > 0 && (
              <details>
                <summary className="cursor-pointer">{t("release.files")} ({entry.files.length})</summary>
                {entry.files.map((file, index) => (
                  <p key={index} className="mt-2 break-all text-xs text-muted">
                    {file.download_url ? (
                      <a href={file.download_url} className="text-accent-strong underline">
                        {t("projectAssets.download")} · {file.filename}
                      </a>
                    ) : <span>{file.filename} · {t("archive.metadata")}</span>} · {file.size} B · SHA-256 {file.sha256}
                  </p>
                ))}
              </details>
            )}
            <p className="text-muted">{entry.can_fork ? t("release.note") : t("release.blocked")}</p>
            {manage && <ReleaseControls locale={locale} slug={project.slug} latest={releases[0].number} entry={entry} />}
            {entry.can_fork && (signedIn
              ? <ForkButton slug={project.slug} number={entry.number} locale={locale} />
              : <Link className="text-accent-strong underline" href={localizedPath("/login", locale)}>{t("release.login")}</Link>)}
          </div>
        </details>
      ))}
    </section>
  );
}
