import { Badge } from "../ui/badge";
import { Icon } from "../ui/icon";
import { Model3DBlock } from "../viewers/model-3d-block";
import type { ProjectAsset } from "../../lib/api";
import { getT } from "../../lib/i18n/dictionaries";
import { formatBytes, formatDate } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";

const IMAGE_FORMATS = new Set(["jpg", "png", "webp"]);

export function ProjectAssetGrid({
  locale,
  assets,
}: {
  locale: Locale;
  assets: ProjectAsset[];
}) {
  const t = getT(locale);

  if (assets.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-border bg-surface-2 p-6 text-center">
        <Icon name="folder" className="mx-auto h-7 w-7 text-faint" />
        <p className="text-sm mt-2 font-medium">
          {t("projectAssets.emptyTitle")}
        </p>
        <p className="text-xs mt-1 text-muted">
          {t("projectAssets.emptyDescription")}
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      {assets.map((asset) => {
        const title = asset.display_name ?? asset.filename;
        const previewable = asset.preview_url !== null;
        return (
          <article
            key={asset.id}
            className="min-w-0 rounded-xl border border-border bg-surface p-4 shadow-sm [overflow-wrap:anywhere]"
          >
            <div className="flex flex-wrap items-start gap-2">
              <div className="min-w-0 basis-full">
                <h3 className="truncate text-sm font-semibold">{title}</h3>
                <p className="mt-0.5 truncate text-xs text-muted">
                  {asset.filename} · {asset.format.toUpperCase()}
                </p>
              </div>
              <Badge tone="neutral">
                {asset.asset_type === "pcb" ? asset.format === "kicad_sch" ? (locale==="cs" ? "Schéma" : "Schematic") : asset.format === "kicad_mod" ? (locale==="cs" ? "Pouzdro" : "Footprint") : "PCB" : asset.asset_type === "firmware" ? "Firmware" : asset.asset_type === "image"
                  ? t("projectAssets.image")
                  : t("projectAssets.model")}
              </Badge>
              {!previewable ? (
                <Badge tone="warning">{t("projectAssets.downloadOnly")}</Badge>
              ) : null}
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
                  className="h-40 w-full object-cover"
                />
              </a>
            ) : (
              <div className="mt-3 grid w-full grid-cols-1 aspect-square place-items-center rounded-xl border border-border bg-surface-2">
                <Icon name="cube" className="h-8 w-8 text-faint" />
                <p className="text-xs mt-2 text-muted">
                  {t("projectAssets.noPreviewNote")}
                </p>
              </div>
            )}

            <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
              <span>
                {t("projectAssets.size")}:{" "}
                {formatBytes(asset.size_bytes, locale)}
              </span>
              <span>
                {t("projectAssets.updated")}:{" "}
                {formatDate(asset.created_at, locale)}
              </span>
            </div>

            {asset.description ? (
              <p className="mt-2 text-xs text-muted">{asset.description}</p>
            ) : null}

            <div className="mt-3 flex flex-wrap items-center gap-2">
              <a
                href={asset.download_url}
                className="inline-flex items-center gap-1.5 rounded-md border border-border px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:bg-surface-2"
              >
                <Icon name="download" className="h-3.5 w-3.5" />
                {t("projectAssets.download")}
              </a>
              {previewable ? (
                <a
                  href={asset.preview_url!}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
                >
                  <Icon name="external" className="h-3.5 w-3.5" />
                  {t("projectAssets.preview")}
                </a>
              ) : null}
              <span
                className="ml-auto truncate font-mono text-[10px] text-faint"
                title={asset.sha256}
              >
                SHA-256 {asset.sha256.slice(0, 16)}…
              </span>
            </div>
          </article>
        );
      })}
    </div>
  );
}
