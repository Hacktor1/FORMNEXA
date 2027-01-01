"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  ApiError,
  type OwnerModelDetail,
} from "../../lib/api";
import {
  clientDeleteModelFile,
  clientFetchModel,
  clientUploadModelFile,
} from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import { formatBytes } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";
import { Button } from "../ui/button";
import { EmptyState } from "../ui/empty-state";
import { Icon } from "../ui/icon";
import { Model3DPreview } from "../viewers/model-3d-preview";

const MAX_MODEL_FILE_BYTES = 50 * 1024 * 1024;
const SUPPORTED_FORMATS = new Set(["stl", "3mf", "glb"]);

type ModelFileManagerProps = {
  locale: Locale;
  model: OwnerModelDetail;
  onModelChange: (model: OwnerModelDetail) => void;
};

function extensionOf(filename: string): string {
  return filename.split(".").pop()?.toLowerCase() ?? "";
}

function uploadErrorMessage(
  error: unknown,
  t: ReturnType<typeof getT>,
): string {
  if (!(error instanceof ApiError)) return t("modelFiles.uploadError");
  const quota = /quota/i.test(error.message);
  switch (error.status) {
    case 400:
      return t("modelFiles.uploadError400");
    case 401:
      return t("modelFiles.uploadError401");
    case 403:
      return quota ? t("modelFiles.quotaError") : t("modelFiles.uploadError403");
    case 404:
      return t("modelFiles.uploadError404");
    case 409:
      return quota ? t("modelFiles.quotaError") : t("modelFiles.uploadError409");
    case 413:
      return t("modelFiles.uploadError413");
    case 422:
      return t("modelFiles.uploadError422");
    case 0:
      return t("modelFiles.networkError");
    default:
      return t("modelFiles.uploadError");
  }
}

function deleteErrorMessage(
  error: unknown,
  t: ReturnType<typeof getT>,
): string {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 401:
        return t("modelFiles.deleteError401");
      case 403:
        return t("modelFiles.deleteError403");
      case 404:
        return t("modelFiles.deleteError404");
      case 409:
        return t("modelFiles.deleteError409");
      default:
        return t("modelFiles.deleteError");
    }
  }
  return t("modelFiles.deleteError");
}

function purposeLabel(
  purpose: OwnerModelDetail["files"][number]["purpose"],
  t: ReturnType<typeof getT>,
): string {
  if (purpose === "primary") return t("modelFiles.primary");
  if (purpose === "source") return t("modelFiles.source");
  return t("modelFiles.preview");
}

function statusBadge(
  file: OwnerModelDetail["files"][number],
  t: ReturnType<typeof getT>,
): string | null {
  if (file.purpose === "primary" && file.is_current) return t("modelFiles.current");
  if (file.purpose === "primary") return t("modelFiles.superseded");
  return null;
}

function isScanning(state: string | undefined) {
  return state === "pending" || state === "scanning";
}

export function ModelFileManager({
  locale,
  model,
  onModelChange,
}: ModelFileManagerProps) {
  const t = getT(locale);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [purpose, setPurpose] =
    useState<OwnerModelDetail["files"][number]["purpose"]>("primary");
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState<number | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [previewFileId, setPreviewFileId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const files = model.files;
  useEffect(() => {
    if (uploading || deletingId !== null || !model.files.some((file) => isScanning(file.scan_state))) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const updated = await clientFetchModel(model.slug);
        if (cancelled) return;
        if (model.files.some((file) =>
          file.scan_state !== updated.files.find((next) => next.id === file.id)?.scan_state
        )) {
          onModelChange(updated);
          return;
        }
      } catch {
        // Back off during a temporary API outage.
        if (!cancelled) timer = setTimeout(poll, 15000);
        return;
      }
      timer = setTimeout(poll, 5000);
    }
    timer = setTimeout(poll, 2000);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [model, uploading, deletingId, onModelChange]);

  const currentPrimary = files.find(
    (file) => file.purpose === "primary" && file.is_current,
  );
  const previewFile = files.find((file) => file.id === previewFileId) ?? null;

  async function handleUpload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedFile) {
      setError(t("modelFiles.selectFile"));
      return;
    }
    if (!SUPPORTED_FORMATS.has(extensionOf(selectedFile.name))) {
      setError(t("modelFiles.unsupportedFormat"));
      return;
    }
    if (selectedFile.size > MAX_MODEL_FILE_BYTES) {
      setError(t("modelFiles.fileTooLarge"));
      return;
    }

    setUploading(true);
    setProgress(0);
    setError(null);
    setNotice(null);

    try {
      const next = await clientUploadModelFile(
        model.slug,
        selectedFile,
        purpose,
        (value) => setProgress(value),
      );
      onModelChange(next);
      setNotice(t("modelFiles.uploadSuccess"));
      setProgress(null);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
    } catch (caught) {
      setError(uploadErrorMessage(caught, t));
      setProgress(null);
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(file: OwnerModelDetail["files"][number]) {
    const confirmed =
      file.purpose === "primary" && file.is_current
        ? window.confirm(
            t("modelFiles.deletePrimaryConfirm", { filename: file.filename }),
          )
        : window.confirm(
            t("modelFiles.deleteConfirmWithFilename", {
              filename: file.filename,
            }),
          );
    if (!confirmed) return;

    setDeletingId(file.id);
    setError(null);
    setNotice(null);
    try {
      await clientDeleteModelFile(model.slug, file.id);
      const refreshed = await clientFetchModel(model.slug);
      onModelChange(refreshed);
      setNotice(t("modelFiles.deleteSuccess"));
    } catch (caught) {
      setError(deleteErrorMessage(caught, t));
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <section
      aria-labelledby="model-files-title"
      className="rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="model-files-title" className="text-h3">
            {t("modelFiles.title")}
          </h2>
          <p className="text-small mt-1 max-w-2xl text-muted">
            {t("modelFiles.subtitle")}
          </p>
        </div>
        <Badge tone="neutral">{files.length}</Badge>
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

      <form onSubmit={handleUpload} className="mt-6 grid gap-4 sm:grid-cols-[minmax(0,1fr)_12rem]">
        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("modelFiles.fileLabel")}</span>
          <input
            ref={fileInputRef}
            type="file"
            accept=".stl,.3mf,.glb"
            onChange={(event) =>
              setSelectedFile(event.target.files?.[0] ?? null)
            }
            disabled={uploading}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors file:mr-3 file:h-10 file:rounded-md file:border-0 file:bg-surface-2 file:px-3 file:text-sm file:font-medium file:text-foreground disabled:opacity-60"
          />
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">
            {t("modelFiles.purposeLabel")}
          </span>
          <select
            value={purpose}
            onChange={(event) =>
              setPurpose(event.target.value as OwnerModelDetail["files"][number]["purpose"])
            }
            disabled={uploading}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/30 disabled:opacity-60"
          >
            <option value="primary">{t("modelFiles.primary")}</option>
            <option value="source">{t("modelFiles.source")}</option>
            <option value="preview">{t("modelFiles.purposePreview")}</option>
          </select>
        </label>

        <div className="flex items-end sm:col-span-2">
          <Button
            type="submit"
            variant="primary"
            disabled={uploading || !selectedFile}
          >
            {uploading ? t("modelFiles.uploading") : t("modelFiles.uploadButton")}
          </Button>
        </div>
      </form>

      <p className="mt-3 text-xs text-faint">{t("modelFiles.accepted")}</p>
      {purpose === "primary" && currentPrimary ? (
        <p className="mt-1 text-xs text-warning">
          {t("modelFiles.primaryReplacement")}
        </p>
      ) : null}
      {purpose === "source" ? (
        <p className="mt-1 text-xs text-muted">{t("modelFiles.sourceHint")}</p>
      ) : null}
      {purpose === "preview" ? (
        <p className="mt-1 text-xs text-muted">{t("modelFiles.previewHint")}</p>
      ) : null}

      {uploading ? (
        <div
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress ?? 0}
          aria-label={t("modelFiles.uploading")}
          className="mt-4"
        >
          <div className="h-2 w-full overflow-hidden rounded-full bg-surface-2">
            <div
              className="h-full rounded-full bg-accent transition-all"
              style={{ width: `${progress ?? 0}%` }}
            />
          </div>
          <p className="mt-1 text-xs text-muted">
            {t("modelFiles.uploadProgress", { percent: progress ?? 0 })}
          </p>
        </div>
      ) : null}

      <div className="mt-8 border-t border-border pt-6">
        <h3 className="text-h4">{t("modelFiles.listTitle")}</h3>
        {files.length === 0 ? (
          <EmptyState
            icon={<Icon name="upload" className="h-5 w-5" />}
            title={t("modelFiles.emptyTitle")}
            description={t("modelFiles.emptyDescription")}
          />
        ) : (
          <ul className="mt-3 divide-y divide-border overflow-hidden rounded-lg border border-border">
            {files.map((file) => {
              const status = statusBadge(file, t);
              const canPreview =
                file.scan_state === "clean" && file.format === "glb" && Boolean(file.preview_url);
              const isDeleting = deletingId === file.id;
              return (
                <li key={file.id} className="p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">
                        {file.filename}
                      </p>
                      <p className="mt-1 text-xs text-muted">
                        {file.format.toUpperCase()} · {formatBytes(file.size, locale)}
                        {" · "}
                        {purposeLabel(file.purpose, t)}
                        {status ? ` · ${status}` : ""}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      {canPreview ? (
                        <Button
                          type="button"
                          variant="secondary"
                          size="sm"
                          onClick={() => setPreviewFileId(file.id)}
                        >
                          {t("modelFiles.preview")}
                        </Button>
                      ) : null}
                      <span role="status" className="text-xs text-muted">
                        {file.scan_state === "clean" ? t("modelFiles.clean")
                          : isScanning(file.scan_state) ? t("modelFiles.pending")
                          : file.scan_state === "infected" ? t("modelFiles.infected")
                          : t("modelFiles.failed")}
                      </span>
                      {file.scan_state === "clean" && file.download_url ? (
                        <a
                          href={file.download_url}
                          className="inline-flex h-8 items-center rounded-md px-3 text-xs font-medium text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
                        >
                          {t("modelFiles.download")}
                        </a>
                      ) : (
                        <span className="text-xs text-faint">
                          {t("modelFiles.unavailable")}
                        </span>
                      )}
                      <Button
                        type="button"
                        variant="danger"
                        size="sm"
                        disabled={isDeleting}
                        onClick={() => void handleDelete(file)}
                      >
                        {isDeleting ? t("modelFiles.deleting") : t("modelFiles.delete")}
                      </Button>
                    </div>
                  </div>

                  {file.purpose === "primary" && !file.is_current ? (
                    <p className="mt-2 text-xs text-warning">
                      {t("modelFiles.supersededNote")}
                    </p>
                  ) : null}
                  {file.purpose === "source" ? (
                    <p className="mt-2 text-xs text-muted">
                      {t("modelFiles.sourceNote")}
                    </p>
                  ) : null}
                  {file.purpose === "preview" ? (
                    <p className="mt-2 text-xs text-muted">
                      {t("modelFiles.previewNote")}
                    </p>
                  ) : null}
                  {file.format !== "glb" ? (
                    <p className="mt-2 text-xs text-faint">
                      {t("modelFiles.noBrowserPreview", {
                        format: file.format.toUpperCase(),
                      })}
                    </p>
                  ) : null}
                  {file.format === "glb" && !file.preview_url ? (
                    <p className="mt-2 text-xs text-warning">
                      {t("modelFiles.missingPreview")}
                    </p>
                  ) : null}
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {previewFile?.preview_url ? (
        <div className="mt-6 rounded-xl border border-border bg-surface-2 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h4 className="text-sm font-medium">{previewFile.filename}</h4>
              <p className="text-xs text-muted">
                {t("modelFiles.previewOf", {
                  format: previewFile.format.toUpperCase(),
                })}
              </p>
            </div>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => setPreviewFileId(null)}
            >
              {t("modelFiles.closePreview")}
            </Button>
          </div>
          <div className="mt-3">
            <Model3DPreview
              src={previewFile.preview_url}
              alt={`${previewFile.filename} preview`}
              locale={locale}
            />
          </div>
        </div>
      ) : null}
    </section>
  );
}

function Badge({
  children,
  tone,
}: {
  children: ReactNode;
  tone: "neutral" | "accent" | "success" | "warning" | "danger";
}) {
  const tones = {
    neutral: "border-border bg-surface-2 text-muted",
    accent: "border-accent/20 bg-accent/10 text-accent-strong",
    success: "border-success/20 bg-success/10 text-success",
    warning: "border-warning/20 bg-warning/10 text-warning",
    danger: "border-danger/20 bg-danger/10 text-danger",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-medium ${tones[tone]}`}
    >
      {children}
    </span>
  );
}