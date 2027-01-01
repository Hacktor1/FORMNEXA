"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { ApiError } from "../../lib/api";
import { clientApiRequest } from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { Icon } from "../ui/icon";

type Props = { locale: Locale; kind: "model" | "project" | "comment"; slug: string };

export function ReportContent({ locale, kind, slug }: Props) {
  const t = getT(locale);
  const [state, setState] = useState<"idle" | "busy" | "sent" | "login" | "verify" | "limit" | "error">("idle");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (state === "busy") return;
    const data = new FormData(event.currentTarget);
    setState("busy");
    try {
      await clientApiRequest("/api/reports", {
        method: "POST",
        body: { kind, slug, reason: data.get("reason"), details: data.get("details") },
      });
      setState("sent");
    } catch (error) {
      const status = error instanceof ApiError ? error.status : 0;
      setState(status === 401 ? "login" : status === 403 ? "verify" : status === 429 ? "limit" : "error");
    }
  }

  return (
    <details className="mt-6 border-t border-border pt-4 text-sm text-muted">
      <summary className="w-fit cursor-pointer rounded-sm py-2 hover:text-foreground">
        <Icon name="alert" className="mx-1 inline h-4 w-4" /> {kind === "comment" ? t("discussion.report") : t("report.title")}
      </summary>
      {state === "sent" ? (
        <p role="status" className="py-3 text-success">{t("report.sent")}</p>
      ) : (
        <form method="post" onSubmit={submit} className="mt-2 grid max-w-lg gap-4 rounded-lg border border-border bg-surface p-4">
          <label className="grid gap-2">
            {t("report.reason")}
            <select name="reason" required defaultValue="" className="rounded-md border border-border-strong bg-bg p-3 text-foreground">
              <option value="" disabled>{t("report.choose")}</option>
              <option value="spam">{t("report.spam")}</option>
              <option value="rights">{t("report.rights")}</option>
              <option value="unsafe">{t("report.unsafe")}</option>
              <option value="other">{t("report.other")}</option>
            </select>
          </label>
          <label className="grid gap-2">
            {t("report.details")}
            <textarea name="details" rows={3} maxLength={1000} className="rounded-md border border-border-strong bg-bg p-3 text-foreground" />
          </label>
          <button type="submit" disabled={state === "busy"} className="w-fit rounded-md bg-accent px-4 py-3 font-medium text-accent-foreground disabled:opacity-60">
            {state === "busy" ? t("report.busy") : t("report.send")}
          </button>
          {state === "login" && <Link className="text-accent underline" href={localizedPath("/login", locale)}>{t("report.login")}</Link>}
          {(state === "verify" || state === "limit" || state === "error") && (
            <p role="alert" className="text-danger">{t(`report.${state}`)}</p>
          )}
        </form>
      )}
    </details>
  );
}
