"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ApiError, type CreatorSummary, type ProjectDetail } from "../../lib/api";
import { clientApiRequest } from "../../lib/client-api";
import { localizedPath } from "../../lib/i18n/routing";
import { getT } from "../../lib/i18n/dictionaries";
import { formatDate } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";
import { ReportContent } from "../pages/report-content";
import { Button } from "../ui/button";

type Comment = { kind: string; id: number; creator: CreatorSummary; body: string; version: number | null; can_hide: boolean; created_at: string };
type Page = { more: boolean; threads: (Comment & { replies: Comment[] })[] };

export function Discussion({ project, signedIn, locale }: { project: ProjectDetail; signedIn: boolean; locale: Locale }) {
  const t = getT(locale);
  const url = "/api/projects/" + encodeURIComponent(project.slug) + "/comments";
  const [page, setPage] = useState<Page | null>(null);
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [reply, setReply] = useState<Comment | null>(null);
  const [kind, setKind] = useState("");
  const cs = locale === "cs";
  const labels: Record<string, string> = cs
    ? { comment: "Komentář", suggestion: "Návrh", correction: "Oprava", translation: "Překlad" }
    : { comment: "Comment", suggestion: "Suggestion", correction: "Correction", translation: "Translation" };
  const options = Object.entries(labels).map(([value, label]) =>
    <option key={value} value={value}>{label}</option>);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const input = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetch(url + "?offset=" + offset + (kind ? "&kind=" + kind : ""), { cache: "no-store", signal: controller.signal })
      .then(async (r) => {
        if (!r.ok) throw Error();
        const data = await r.json();
        if (!controller.signal.aborted) setPage(data);
      }).catch(() => { if (!controller.signal.aborted) setError(getT(locale)("discussion.error")); });
    return () => controller.abort();
  }, [url, offset, revision, locale, kind]);

  function refresh(start: number) {
    setOffset(start);
    setRevision((n) => n + 1);
    setError("");
  }

  async function change(form: HTMLFormElement | null, id?: number) {
    if (busy || (id && !window.confirm(t("discussion.confirm")))) return;
    setBusy(true);
    setError("");
    try {
      if (form) {
        const data = new FormData(form);
        await clientApiRequest(url, { method: "POST", body: {
          kind: data.get("kind") || "comment", body: data.get("body"), parent_id: reply?.id, version: Number(data.get("version")) || null,
        } });
        form.reset();
      } else {
        await clientApiRequest(url + "/" + id, { method: "DELETE" });
      }
      setReply(null);
      refresh(form && !reply ? 0 : offset);
    } catch (e) {
      const status = e instanceof ApiError ? e.status : 0;
      setError(t(status === 403 ? "discussion.profile" : status === 429 ? "discussion.limit" : "discussion.error"));
    } finally {
      setBusy(false);
    }
  }

  function message(item: Comment, root: boolean) {
    return (
      <div key={item.id} className={root ? "py-4" : "ml-4 border-l border-border py-3 pl-4"}>
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
          <Link className="break-all text-accent-strong" href={localizedPath("/creator/" + item.creator.slug, locale)}>
            {item.creator.display_name}
          </Link>
          {item.version && <a href={"#v" + item.version}>v{item.version}</a>}
          {formatDate(item.created_at, locale)}
        </div>
        {root && item.kind !== "comment" && <span className="text-xs text-accent-strong">{labels[item.kind]}</span>}
        <p className="my-3 whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{item.body}</p>
        <div className="flex flex-wrap gap-2">
          {root && signedIn && <Button size="sm" disabled={busy} onClick={() => {
            setReply(item);
            input.current?.focus();
          }}>{t("discussion.reply")}</Button>}
          {item.can_hide && <Button size="sm" disabled={busy} onClick={() => change(null, item.id)}>{t("discussion.hide")}</Button>}
        </div>
        <ReportContent kind="comment" slug={String(item.id)} locale={locale} />
      </div>
    );
  }

  return (
    <section className="mt-8 border-t border-border pt-6" aria-labelledby="thread-title">
      <h2 className="text-h3" id="thread-title">{t("discussion.title")}</h2>
      {signedIn ? (
        <form className="my-4 grid gap-3" onSubmit={(event) => {
          event.preventDefault();
          void change(event.currentTarget);
        }}>
          {reply ? <div className="text-sm">{t("discussion.replying")} {reply.creator.display_name}{" "}
            <Button type="button" size="sm" onClick={() => setReply(null)}>{t("discussion.cancel")}</Button></div>
            : <select name="version" aria-label={t("release.title")} className="rounded-md border border-border bg-surface p-2">
              <option value="">{t("discussion.project")}</option>
              {project.releases?.map((v) => <option key={v.number} value={v.number}>v{v.number}</option>)}
            </select>}
          {!reply && <select name="kind" className="rounded-md border border-border bg-surface p-2"
            aria-label={cs ? "Typ příspěvku" : "Contribution type"} defaultValue={kind || "comment"} key={kind}>
            {options}
          </select>}
          <textarea ref={input} required name="body" maxLength={2000} aria-label={t("discussion.body")}
            placeholder={t("discussion.body")} className="scroll-mt-32 rounded-md border border-border bg-surface p-3" />
          <Button type="submit" disabled={busy} variant="primary" className="justify-self-start">{t("discussion.submit")}</Button>
        </form>
      ) : <Link href={localizedPath("/login", locale)} className="text-sm text-accent-strong">{t("discussion.login")}</Link>}
      {error && <p role="alert">{error} <button onClick={() => refresh(offset)}>{t("common.retry")}</button></p>}
      <label className="my-4 flex flex-wrap items-center gap-3 text-sm">
        {cs ? "Zobrazit příspěvky" : "Show contributions"}
        <select className="rounded-md border border-border bg-surface p-2" value={kind}
          onChange={event => { setKind(event.target.value); setPage(null); setReply(null); refresh(0); }}>
          <option value="">{cs ? "Všechny" : "All"}</option>
          {options}
        </select>
      </label>
      {page?.threads.length === 0 && <p className="my-3 text-sm text-muted">{t("discussion.empty")}</p>}
      {page?.threads.map((row) => <div key={row.id} className="border-b border-border">
        {message(row, true)}
        {row.replies.map((r) => message(r, false))}
      </div>)}
      {offset > 0 && <Button onClick={() => refresh(offset - 10)}>{t("discussion.prev")}</Button>}
      {page?.more && <Button onClick={() => refresh(offset + 10)}>{t("discussion.next")}</Button>}
    </section>
  );
}
