"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, type OwnerModelDetail } from "../../lib/api";
import {
  clientPublishModel,
  clientUnpublishModel,
} from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";
import { Button } from "../ui/button";

type ModelPublishPanelProps = {
  locale: Locale;
  model: OwnerModelDetail;
  onModelChange: (model: OwnerModelDetail) => void;
};

const PUBLISHABLE_FORMATS = new Set(["stl", "3mf", "glb"]);

function publishErrorMessage(
  error: unknown,
  t: ReturnType<typeof getT>,
): string {
  if (error instanceof ApiError) {
    if (error.status === 401) return t("modelPublish.loginError");
    if (error.status === 403) return t("modelPublish.forbidden");
    if (error.status === 404) return t("modelPublish.notFound");
    if (error.status === 409) return t("modelPublish.conflict");
  }
  return t("modelPublish.error");
}

export function ModelPublishPanel({
  locale,
  model,
  onModelChange,
}: ModelPublishPanelProps) {
  const t = getT(locale);
  const router = useRouter();
  const [visibility, setVisibility] = useState<"public" | "unlisted">("public");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const primary = model.files.find(
    (file) => file.purpose === "primary" && file.is_current,
  );
  const scansPassed = model.files.every((file) => file.scan_state === "clean");
  const primaryValid = scansPassed && Boolean(primary && PUBLISHABLE_FORMATS.has(primary.format));
  const isPublished = model.status === "published";

  async function handlePublish() {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const next = await clientPublishModel(model.slug, visibility);
      onModelChange(next);
      setNotice(t("modelPublish.success"));
      router.refresh();
    } catch (caught) {
      setError(publishErrorMessage(caught, t));
    } finally {
      setBusy(false);
    }
  }

  async function handleUnpublish() {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const next = await clientUnpublishModel(model.slug);
      onModelChange(next);
      setNotice(t("modelPublish.unpublishSuccess"));
      router.refresh();
    } catch (caught) {
      setError(publishErrorMessage(caught, t));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section
      aria-labelledby="model-publish-title"
      className="rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="model-publish-title" className="text-h3">
            {t("modelPublish.title")}
          </h2>
          <p className="text-small mt-1 max-w-2xl text-muted">
            {t("modelPublish.subtitle")}
          </p>
        </div>
        <span
          className={
            isPublished
              ? "inline-flex items-center rounded-full border border-success/20 bg-success/10 px-2.5 py-1 text-xs font-medium text-success"
              : "inline-flex items-center rounded-full border border-border bg-surface-2 px-2.5 py-1 text-xs font-medium text-muted"
          }
        >
          {isPublished ? t("modelStatus.published") : t("modelStatus.draft")}
        </span>
      </div>

      {error ? (
        <div
          role="alert"
          className="mt-5 rounded-lg border border-danger/30 bg-danger/10 px-4 py-3 text-sm text-danger"
        >
          {error}
        </div>
      ) : null}
      {notice ? (
        <div
          role="status"
          className="mt-5 rounded-lg border border-success/30 bg-success/10 px-4 py-3 text-sm text-success"
        >
          {notice}
        </div>
      ) : null}

      <div className="mt-5 rounded-lg border border-border bg-surface-2 p-4">
        <p className="text-sm font-medium">{t("modelPublish.currentPrimary")}</p>
        <p className="mt-1 text-sm text-muted">
          {primary
            ? `${primary.filename} (${primary.format.toUpperCase()})`
            : t("modelPublish.noPrimaryFile")}
        </p>
        <p className="mt-2 text-xs text-faint">
          {!scansPassed ? t("modelFiles.blocked") : primaryValid
            ? t("modelPublish.ready")
            : primary
              ? t("modelPublish.primaryInvalid")
              : t("modelPublish.primaryMissing")}
        </p>
      </div>

      {isPublished ? (
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <Button
            type="button"
            variant="secondary"
            onClick={() => void handleUnpublish()}
            disabled={busy}
          >
            {busy ? t("modelPublish.unpublishing") : t("modelPublish.unpublish")}
          </Button>
          <p className="text-xs text-muted">{t("modelPublish.unpublishNote")}</p>
        </div>
      ) : (
        <div className="mt-5 grid gap-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end">
          <label className="flex flex-col gap-2">
            <span className="text-sm font-medium">
              {t("modelPublish.visibilityLabel")}
            </span>
            <select
              value={visibility}
              onChange={(event) =>
                setVisibility(event.target.value as "public" | "unlisted")
              }
              disabled={busy || !primaryValid}
              className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/30 disabled:opacity-60"
            >
              <option value="public">{t("modelVisibility.public")}</option>
              <option value="unlisted">{t("modelVisibility.unlisted")}</option>
            </select>
          </label>
          <Button
            type="button"
            variant="primary"
            onClick={() => void handlePublish()}
            disabled={busy || !primaryValid}
          >
            {busy ? t("modelPublish.publishing") : t("modelPublish.publish")}
          </Button>
        </div>
      )}

      {!primaryValid ? (
        <div
          role="status"
          className="mt-4 rounded-lg border border-warning/30 bg-warning/10 px-4 py-3 text-sm text-warning"
        >
          {primary
            ? t("modelPublish.primaryInvalid")
            : t("modelPublish.primaryMissing")}
        </div>
      ) : null}

      <div className="mt-5 space-y-2 text-xs text-muted">
        <p>{t("modelPublish.publicNote")}</p>
        <p>{t("modelPublish.unlistedNote")}</p>
        <p>{t("modelPublish.privateNote")}</p>
      </div>
    </section>
  );
}