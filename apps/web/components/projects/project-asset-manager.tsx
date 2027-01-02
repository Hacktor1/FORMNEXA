"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { ApiError, type ProjectAsset } from "../../lib/api";
import {
  clientApiRequest,
  clientDeleteProjectAsset,
  clientUpdateProjectAsset,
  clientUploadProjectAsset,
} from "../../lib/client-api";
import { Badge } from "../ui/badge";
import { Button } from "../ui/button";
import { Icon } from "../ui/icon";
import { Model3DBlock } from "../viewers/model-3d-block";
import { getT } from "../../lib/i18n/dictionaries";
import { formatBytes, formatDate } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";

const IMAGE_FORMATS = new Set(["jpg", "png", "webp"]);

export function ProjectAssetManager({
  locale,
  slug,
  initialAssets,
}: {
  locale: Locale;
  slug: string;
  initialAssets: ProjectAsset[];
}) {
  const t = getT(locale);
  const router = useRouter();
  const [refreshing, startTransition] = useTransition();
  const [assets, setAssets] = useState<ProjectAsset[]>(initialAssets);
  const [file, setFile] = useState<File | null>(null);
  const [displayName, setDisplayName] = useState("");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState<"upload" | "delete" | "save" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");

  function sortAssets(items: ProjectAsset[]): ProjectAsset[] {
    return [...items].sort(
      (left, right) => left.sort_order - right.sort_order || left.id - right.id,
    );
  }

  async function handleUpload(
    event: React.FormEvent<HTMLFormElement>,
  ): Promise<void> {
    event.preventDefault();
    if (!file) {
      return;
    }
    setBusy("upload");
    setError(null);
    setMessage(null);

    try {
      const asset = await clientUploadProjectAsset(slug, file, {
        display_name: displayName.trim() || undefined,
        description: description.trim() || undefined,
      });
      setAssets((current) => sortAssets([...current, asset]));
      setMessage(t("projectAssets.uploadSuccess"));
      setFile(null);
      setDisplayName("");
      setDescription("");
      startTransition(() => router.refresh());
    } catch (caught) {
      setError(
        /\.(?:hex|kicad_pcb|kicad_sch|kicad_mod)$/i.test(file.name) && caught instanceof ApiError && caught.status===422
          ? (locale==="cs" ? "Zkontrolujte formát souboru KiCad nebo Intel HEX a limit 8 MiB." : "Check KiCad or Intel HEX format and the 8 MiB limit.")
          : caught instanceof ApiError
          ? caught.message
          : t("projectAssets.uploadError"),
      );
    } finally {
      setBusy(null);
    }
  }

  async function archive(asset: ProjectAsset) {
    if (!asset.archived && !window.confirm(t("archive.confirm"))) return;
    setBusy("save");
    setError(null);
    try {
      const updated = await clientApiRequest<ProjectAsset>(
        `/api/projects/me/${encodeURIComponent(slug)}/assets/${asset.id}/archive?archived=${!asset.archived}`,
        { method: "POST" },
      );
      setAssets((items) => items.map((item) => item.id === asset.id ? updated : item));
      startTransition(() => router.refresh());
    } catch {
      setError(t("archive.failed"));
    } finally {
      setBusy(null);
    }
  }

  async function handleDelete(asset: ProjectAsset): Promise<void> {
    if (!window.confirm(t(asset.can_archive ? "archive.delete" : "projectAssets.deleteConfirm"))) {
      return;
    }
    setBusy("delete");
    setError(null);
    setMessage(null);
    try {
      await clientDeleteProjectAsset(slug, asset.id);
      setAssets((current) => current.filter((item) => item.id !== asset.id));
      setMessage(t("projectAssets.deleteSuccess"));
      startTransition(() => router.refresh());
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : t("projectAssets.deleteError"),
      );
    } finally {
      setBusy(null);
    }
  }

  function startEdit(asset: ProjectAsset): void {
    setEditingId(asset.id);
    setEditName(asset.display_name ?? "");
    setEditDescription(asset.description ?? "");
    setError(null);
    setMessage(null);
  }

  function cancelEdit(): void {
    setEditingId(null);
    setEditName("");
    setEditDescription("");
  }

  async function saveEdit(asset: ProjectAsset): Promise<void> {
    setBusy("save");
    setError(null);
    setMessage(null);
    try {
      const updated = await clientUpdateProjectAsset(slug, asset.id, {
        display_name: editName.trim() || null,
        description: editDescription.trim() || null,
      });
      setAssets((current) =>
        current.map((item) => (item.id === asset.id ? updated : item)),
      );
      setEditingId(null);
      setMessage(t("projectAssets.updateSuccess"));
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : t("projectAssets.updateError"),
      );
    } finally {
      setBusy(null);
    }
  }

  return (
    <section
      aria-labelledby="project-assets-title"
      className="mt-8 border-t border-border pt-6"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="project-assets-title" tabIndex={-1} className="scroll-mt-24 text-h3">
          {t("projectAssets.title")}
        </h2>
        <span className="text-xs text-muted">
          {t("projectAssets.count", { count: String(assets.length) })}
        </span>
      </div>
      <p className="mt-1 text-xs text-muted">{t("projectAssets.subtitle")}</p>

      <form
        onSubmit={handleUpload}
        className="mt-4 rounded-xl border border-border bg-surface-2 p-4"
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="flex flex-col gap-1 sm:col-span-2">
            <span className="text-xs font-medium">
              {t("projectAssets.fileLabel")}
            </span>
            <input
              type="file"
              name="file"
              disabled={busy !== null || refreshing}
              accept=".stl,.3mf,.glb,.jpg,.jpeg,.png,.webp,.hex,.kicad_pcb,.kicad_sch,.kicad_mod"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              required
              className="rounded-md border border-border bg-bg px-3 py-2 text-xs text-foreground outline-none focus:border-accent focus:ring-2 focus:ring-accent/30"
            />
            <span className="text-[11px] text-faint">
              {t("projectAssets.accepted")}
            </span>
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-xs font-medium">
              {t("projectAssets.displayNameLabel")}
            </span>
            <input
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
              maxLength={220}
              placeholder={t("projectAssets.displayNamePlaceholder")}
              className="h-9 rounded-md border border-border bg-bg px-3 text-xs text-foreground outline-none focus:border-accent focus:ring-2 focus:ring-accent/30"
            />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-xs font-medium">
              {t("projectAssets.descriptionLabel")}
            </span>
            <input
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              maxLength={5000}
              placeholder={t("projectAssets.descriptionPlaceholder")}
              className="h-9 rounded-md border border-border bg-bg px-3 text-xs text-foreground outline-none focus:border-accent focus:ring-2 focus:ring-accent/30"
            />
          </label>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <Button type="submit" disabled={busy !== null || refreshing || file === null}>
            <Icon name="upload" className="h-4 w-4" />
            {busy === "upload"
              ? t("projectAssets.uploading")
              : t("projectAssets.uploadButton")}
          </Button>
          <span className="text-[11px] text-faint">
            {t("projectAssets.privateNote")}
          </span>
        </div>
      </form>

      {error ? (
        <div
          role="alert"
          className="mt-3 rounded-lg border border-danger/30 bg-danger/10 px-3 py-2 text-xs text-danger"
        >
          {error}
        </div>
      ) : null}
      {message ? (
        <div
          role="status"
          className="mt-3 rounded-lg border border-success/30 bg-success/10 px-3 py-2 text-xs text-success"
        >
          {message}
        </div>
      ) : null}

      {assets.length === 0 ? (
        <div className="mt-4 rounded-xl border border-dashed border-border bg-surface-2 p-6 text-center">
          <Icon name="folder" className="mx-auto h-7 w-7 text-faint" />
          <p className="text-sm mt-2 font-medium">
            {t("projectAssets.emptyTitle")}
          </p>
          <p className="text-xs mt-1 text-muted">
            {t("projectAssets.emptyDescription")}
          </p>
        </div>
      ) : (
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {assets.map((asset) => {
            const title = asset.display_name ?? asset.filename;
            const editing = editingId === asset.id;
            return (
              <article
                key={asset.id}
                className="rounded-xl border border-border bg-surface p-4 shadow-sm"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="truncate text-sm font-semibold">{title}</h3>
                    <p className="mt-0.5 truncate text-xs text-muted">
                      {asset.archived && <strong>{t("archive.label")} · </strong>}{asset.filename} · {asset.format.toUpperCase()}
                    </p>
                  </div>
                  <Badge tone="neutral">
                    {asset.asset_type === "pcb" ? asset.format === "kicad_sch" ? (locale==="cs" ? "Schéma" : "Schematic") : asset.format === "kicad_mod" ? (locale==="cs" ? "Pouzdro" : "Footprint") : "PCB" : asset.asset_type === "firmware" ? "Firmware" : asset.asset_type === "image"
                      ? t("projectAssets.image")
                      : t("projectAssets.model")}
                  </Badge>
                </div>

                {asset.format === "glb" ? (
                  <div className="mt-3">
                    <Model3DBlock
                      url={asset.preview_url}
                      format="glb"
                      alt={`${title} 3D preview`}
                      locale={locale}
                    />
                  </div>
                ) : asset.preview_url && IMAGE_FORMATS.has(asset.format) ? (
                  <a
                    href={asset.preview_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 block overflow-hidden rounded-xl border border-border bg-surface-2"
                  >
                    <img
                      src={asset.preview_url}
                      alt={`${title} preview`}
                      className="h-32 w-full object-cover"
                    />
                  </a>
                ) : (
                  <div className="mt-3 grid aspect-square place-items-center rounded-xl border border-border bg-surface-2">
                    <Icon name="cube" className="h-7 w-7 text-faint" />
                    <p className="text-[11px] mt-1 text-muted">
                      {t("projectAssets.noPreview")}
                    </p>
                  </div>
                )}

                <div className="mt-2 text-[11px] text-muted">
                  {t("projectAssets.size")}:{" "}
                  {formatBytes(asset.size_bytes, locale)}
                  {" · "}
                  {t("projectAssets.updated")}:{" "}
                  {formatDate(asset.created_at, locale)}
                </div>

                {editing ? (
                  <div className="mt-3 space-y-2">
                    <input
                      value={editName}
                      onChange={(event) => setEditName(event.target.value)}
                      maxLength={220}
                      aria-label={t("projectAssets.displayNameLabel")}
                      placeholder={t("projectAssets.displayNamePlaceholder")}
                      className="h-8 w-full rounded-md border border-border bg-bg px-2.5 text-xs text-foreground outline-none focus:border-accent focus:ring-2 focus:ring-accent/30"
                    />
                    <input
                      value={editDescription}
                      onChange={(event) =>
                        setEditDescription(event.target.value)
                      }
                      maxLength={5000}
                      aria-label={t("projectAssets.descriptionLabel")}
                      placeholder={t("projectAssets.descriptionPlaceholder")}
                      className="h-8 w-full rounded-md border border-border bg-bg px-2.5 text-xs text-foreground outline-none focus:border-accent focus:ring-2 focus:ring-accent/30"
                    />
                    <div className="flex flex-wrap gap-2">
                      <Button
                        type="button"
                        size="sm"
                        disabled={busy !== null}
                        onClick={() => void saveEdit(asset)}
                      >
                        {busy === "save"
                          ? t("projectAssets.saving")
                          : t("projectAssets.save")}
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="ghost"
                        disabled={busy !== null}
                        onClick={cancelEdit}
                      >
                        {t("common.cancel")}
                      </Button>
                    </div>
                  </div>
                ) : (
                  <div className="mt-3 flex flex-wrap items-center gap-2">
                    {(asset.asset_type==="pcb" || asset.asset_type==="firmware") && asset.scan_state!=="clean" ?
                      <button type="button" className="text-sm text-accent-strong" onClick={()=>window.location.reload()}>
                        {locale==="cs"?"Soubor není schválen · obnovit stav":"File not approved · refresh status"}
                      </button> : <a
                      href={asset.download_url}
                      className="inline-flex items-center gap-1.5 rounded-md border border-border px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:bg-surface-2"
                    >
                      <Icon name="download" className="h-3.5 w-3.5" />
                      {t("projectAssets.download")}
                    </a>}
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      disabled={busy !== null}
                      onClick={() => startEdit(asset)}
                    >
                      <Icon name="pencil" className="h-3.5 w-3.5" />
                      {t("projectAssets.edit")}
                    </Button>
                    {asset.can_archive && <Button type="button" size="sm" disabled={busy !== null}
                      onClick={() => archive(asset)}>
                      <Icon name="folder" className="h-4 w-4" />
                      {t(asset.archived ? "archive.restore" : "archive.keep")}
                    </Button>}
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      disabled={busy !== null}
                      onClick={() => void handleDelete(asset)}
                      className="text-danger hover:bg-danger/10"
                    >
                      <Icon name="trash" className="h-3.5 w-3.5" />
                      {busy === "delete" && editingId === asset.id
                        ? t("projectAssets.deleting")
                        : t("projectAssets.delete")}
                    </Button>
                    <span
                      className="ml-auto truncate font-mono text-[10px] text-faint"
                      title={asset.sha256}
                    >
                      SHA-256 {asset.sha256.slice(0, 16)}…
                    </span>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
