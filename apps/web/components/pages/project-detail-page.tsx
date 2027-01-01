import { ReportContent } from "./report-content";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ApiError, type ProjectAsset } from "../../lib/api";
import { Badge } from "../ui/badge";
import { EmptyState } from "../ui/empty-state";
import { ErrorState } from "../ui/error-state";
import { Icon } from "../ui/icon";
import { ProjectActions } from "../projects/project-actions";
import { ProjectAssetGrid } from "../projects/project-asset-grid";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { formatBytes, formatDate } from "../../lib/i18n/format";
import { categoryLabel } from "../../lib/categories";
import type { Locale } from "../../lib/i18n/types";
import {
  fetchOwnedProject,
  fetchOwnedProjectAssets,
  fetchPublicProject,
  fetchPublicProjectAssets,
  getServerSession,
} from "../../lib/server-api";

export async function ProjectDetailPage({
  locale,
  slug,
}: {
  locale: Locale;
  slug: string;
}) {
  const t = getT(locale);
  const session = await getServerSession();

  let project;
  try {
    project = await fetchPublicProject(slug);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      if (!session) notFound();
      try {
        project = await fetchOwnedProject(slug);
      } catch {
        notFound();
      }
    } else {
      throw error;
    }
  }

  let isOwner = false;
  let ownedProject;
  if (session) {
    try {
      ownedProject = await fetchOwnedProject(slug);
      isOwner = ownedProject.slug === project.slug;
    } catch {
      isOwner = false;
    }
  }

  let assets: ProjectAsset[] = [];
  let assetsError = false;
  try {
    assets = isOwner
      ? (await fetchOwnedProjectAssets(slug)).assets
      : (await fetchPublicProjectAssets(slug)).assets;
  } catch {
    assetsError = true;
  }

  const sectionLinks = [
    { id: "overview", label: t("projectDetail.overview") },
    { id: "description", label: t("projectDetail.description") },
    { id: "assets", label: t("projectDetail.files") },
  ];

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-4">
        <Link
          href={localizedPath("/projects", locale)}
          className="inline-flex items-center gap-2 text-sm text-muted transition-colors hover:text-foreground"
        >
          <Icon name="arrow-left" className="h-4 w-4" />
          {t("projectDetail.backToProjects")}
        </Link>
      </div>

      <nav
        aria-label={t("projectDetail.sections")}
        className="sticky top-3 z-10 mb-6 flex flex-wrap gap-2 rounded-xl border border-border bg-surface/95 p-2 shadow-sm backdrop-blur"
      >
        {sectionLinks.map((section) => (
          <a
            key={section.id}
            href={`#${section.id}`}
            className="inline-flex h-8 items-center rounded-md px-3 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
          >
            {section.label}
          </a>
        ))}
      </nav>

      <article
        id="overview"
        className="scroll-mt-24 rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8"
      >
        <div className="flex flex-wrap items-center gap-2">
          <Badge
            tone={project.status === "published" ? "success" : "warning"}
            dot
          >
            {project.status === "published"
              ? t("project.published")
              : t("project.draft")}
          </Badge>
          <Badge
            tone={
              project.visibility === "public"
                ? "accent"
                : project.visibility === "unlisted"
                  ? "warning"
                  : "neutral"
            }
          >
            {project.visibility === "public"
              ? t("project.public")
              : project.visibility === "unlisted"
                ? t("project.unlisted")
                : t("project.private")}
          </Badge>
          {project.category ? (
            <Badge tone="neutral">
              {categoryLabel(project.category.slug, locale)}
            </Badge>
          ) : null}
        </div>

        <h1 className="text-h2 mt-4">{project.title}</h1>
        {project.summary ? (
          <p className="text-body mt-2 text-muted">{project.summary}</p>
        ) : null}

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full border border-border bg-accent/10 text-sm font-semibold text-accent-strong">
            {project.creator.display_name
              .trim()
              .split(/\s+/)
              .map((part) => part.charAt(0))
              .join("")
              .slice(0, 2)
              .toUpperCase() || "F"}
          </div>
          <div className="min-w-0">
            <Link
              href={localizedPath(`/creator/${project.creator.slug}`, locale)}
              className="text-sm font-medium text-foreground hover:underline"
            >
              {project.creator.display_name}
            </Link>
            <p className="text-xs text-muted">@{project.creator.slug}</p>
          </div>
        </div>

        <dl className="mt-6 grid gap-4 border-t border-border pt-5 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <dt className="text-xs font-medium uppercase tracking-wide text-faint">
              {t("projectDetail.category")}
            </dt>
            <dd className="text-sm text-foreground">
              {project.category ? (
                <Link
                  href={localizedPath("/projects", locale)}
                  className="hover:underline"
                >
                  {categoryLabel(project.category.slug, locale)}
                </Link>
              ) : (
                t("categories.uncategorized")
              )}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-wide text-faint">
              {t("projectDetail.license")}
            </dt>
            <dd className="text-sm text-foreground">
              {project.license ? (
                <span className="inline-flex flex-wrap items-center gap-2">
                  {project.license.name}
                  {project.license.source_url ? (
                    <a
                      href={project.license.source_url}
                      target="_blank"
                      rel="noreferrer noopener"
                      className="text-accent-strong hover:underline"
                    >
                      {t("projectDetail.license")}
                      <Icon name="external" className="h-3 w-3" />
                    </a>
                  ) : null}
                </span>
              ) : (
                t("projectDetail.noLicense")
              )}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-wide text-faint">
              {t("projectDetail.status")}
            </dt>
            <dd className="text-sm text-foreground">
              {project.status === "published"
                ? t("project.published")
                : t("project.draft")}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-wide text-faint">
              {t("projectDetail.updated")}
            </dt>
            <dd className="text-sm text-foreground">
              {formatDate(project.updated_at, locale)}
            </dd>
          </div>
        </dl>

        {project.license ? (
          <div className="mt-4 rounded-xl border border-border bg-surface-2 p-4">
            <p className="text-sm font-medium">{project.license.name}</p>
            <div className="mt-2 flex flex-wrap gap-2 text-xs text-muted">
              <Badge tone={project.license.commercial_use ? "success" : "neutral"}>
                {t("projectDetail.licenseCommercial")}:{" "}
                {project.license.commercial_use
                  ? t("modelCard.yes")
                  : t("modelCard.no")}
              </Badge>
              <Badge
                tone={project.license.modification_allowed ? "success" : "neutral"}
              >
                {t("projectDetail.licenseModification")}:{" "}
                {project.license.modification_allowed
                  ? t("modelCard.yes")
                  : t("modelCard.no")}
              </Badge>
              <Badge
                tone={project.license.attribution_required ? "warning" : "neutral"}
              >
                {t("projectDetail.licenseAttribution")}:{" "}
                {project.license.attribution_required
                  ? t("modelCard.yes")
                  : t("modelCard.no")}
              </Badge>
            </div>
          </div>
        ) : null}

        <div id="description" className="scroll-mt-24 mt-8 border-t border-border pt-6">
          <h2 className="text-h3">{t("projectDetail.description")}</h2>
          {project.description ? (
            <p className="text-body mt-2 whitespace-pre-line text-muted">
              {project.description}
            </p>
          ) : (
            <p className="text-small mt-2 text-muted">
              {t("projectDetail.noDescription")}
            </p>
          )}
        </div>

        <div
          id="assets"
          className="scroll-mt-24 mt-8 border-t border-border pt-6"
        >
          <div className="flex flex-wrap items-end justify-between gap-2">
            <div>
              <h2 className="text-h3">{t("projectAssets.title")}</h2>
              <p className="mt-1 text-xs text-muted">
                {t("projectAssets.count", { count: String(assets.length) })}
              </p>
            </div>
            <Badge tone="neutral">{t("projectAssets.filesTitle")}</Badge>
          </div>

          <div className="mt-4">
            {assetsError ? (
              <ErrorState
                title={t("projectAssets.loadErrorTitle")}
                description={t("projectAssets.loadErrorDescription")}
                actionLabel={t("common.retry")}
                actionHref={localizedPath(`/projects/${slug}`, locale)}
              />
            ) : assets.length === 0 ? (
              <EmptyState
                icon={<Icon name="folder" className="h-5 w-5" />}
                title={t("projectAssets.emptyTitle")}
                description={t("projectDetail.assetsEmpty")}
              />
            ) : (
              <ProjectAssetGrid locale={locale} assets={assets} />
            )}
          </div>

          {assets.length > 0 ? (
            <div className="mt-6 overflow-x-auto rounded-xl border border-border">
              <table className="w-full min-w-[720px] text-left text-sm">
                <caption className="sr-only">
                  {t("projectAssets.filesTitle")}
                </caption>
                <thead>
                  <tr className="border-b border-border bg-surface-2 text-xs uppercase tracking-wide text-faint">
                    <th scope="col" className="px-3 py-2 font-medium">
                      {t("projectAssets.fileLabel")}
                    </th>
                    <th scope="col" className="px-3 py-2 font-medium">
                      {t("projectAssets.assetType")}
                    </th>
                    <th scope="col" className="px-3 py-2 font-medium">
                      {t("projectAssets.size")}
                    </th>
                    <th scope="col" className="px-3 py-2 font-medium">
                      {t("projectAssets.updated")}
                    </th>
                    <th scope="col" className="px-3 py-2 font-medium">
                      {t("projectAssets.download")}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {assets.map((asset) => {
                    const title = asset.display_name ?? asset.filename;
                    return (
                      <tr
                        key={asset.id}
                        className="border-b border-border last:border-0"
                      >
                        <td className="max-w-xs px-3 py-2">
                          <span className="block truncate font-medium">
                            {title}
                          </span>
                          <span className="block truncate text-xs text-muted">
                            {asset.filename}
                          </span>
                        </td>
                        <td className="px-3 py-2 text-muted">
                          {asset.asset_type === "image"
                            ? t("projectAssets.image")
                            : t("projectAssets.model")}{" "}
                          · {asset.format.toUpperCase()}
                        </td>
                        <td className="whitespace-nowrap px-3 py-2 text-muted">
                          {formatBytes(asset.size_bytes, locale)}
                        </td>
                        <td className="whitespace-nowrap px-3 py-2 text-muted">
                          {formatDate(asset.created_at, locale)}
                        </td>
                        <td className="px-3 py-2">
                          <a
                            href={asset.download_url}
                            className="inline-flex items-center gap-1.5 rounded-md border border-border px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:bg-surface-2"
                          >
                            <Icon name="download" className="h-3.5 w-3.5" />
                            {t("projectAssets.download")}
                          </a>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : null}
        </div>

        <div className="mt-6 flex flex-wrap items-center gap-x-4 gap-y-2 text-small text-muted">
          <span>
            {t("projectDetail.updated")}:{" "}
            {formatDate(project.updated_at, locale)}
          </span>
        </div>

        {!isOwner && <ReportContent key={project.slug} kind="project" slug={project.slug} locale={locale} />}
        {isOwner ? (
          <div className="mt-6 border-t border-border pt-5">
            <ProjectActions
              locale={locale}
              slug={project.slug}
              status={project.status}
            />
          </div>
        ) : null}
      </article>
    </div>
  );
}