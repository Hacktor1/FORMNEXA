import Link from "next/link";
import { notFound } from "next/navigation";
import { ApiError, type ProjectAsset } from "../../lib/api";
import { Badge } from "../ui/badge";
import { Icon } from "../ui/icon";
import { ProjectActions } from "../projects/project-actions";
import { ProjectAssetGrid } from "../projects/project-asset-grid";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { formatDate } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";
import {
  fetchOwnedProject,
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

  let project;
  try {
    project = await fetchPublicProject(slug);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      notFound();
    }
    throw error;
  }

  let isOwner = false;
  const session = await getServerSession();
  if (session) {
    try {
      const mine = await fetchOwnedProject(slug);
      isOwner = mine.slug === project.slug;
    } catch {
      isOwner = false;
    }
  }

  let assets: ProjectAsset[] = [];
  try {
    assets = (await fetchPublicProjectAssets(slug)).assets;
  } catch {
    assets = [];
  }

  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6">
        <Link
          href={localizedPath("/projects", locale)}
          className="inline-flex items-center gap-2 text-sm text-muted transition-colors hover:text-foreground"
        >
          <Icon name="arrow-left" className="h-4 w-4" />
          {t("projectDetail.backToProjects")}
        </Link>
      </div>

      <div className="rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8">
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
        </div>

        <h1 className="text-h2 mt-4">{project.title}</h1>
        {project.summary ? (
          <p className="text-body mt-2 text-muted">{project.summary}</p>
        ) : null}

        <div className="mt-6">
          <div className="flex items-center gap-3">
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
        </div>

        {project.description ? (
          <div className="mt-8 border-t border-border pt-6">
            <h2 className="text-h3">{t("projectDetail.description")}</h2>
            <p className="text-body mt-2 whitespace-pre-line text-muted">
              {project.description}
            </p>
          </div>
        ) : null}

        {assets.length > 0 ? (
          <section className="mt-8 border-t border-border pt-6">
            <h2 className="text-h3">{t("projectAssets.title")}</h2>
            <p className="mt-1 text-xs text-muted">
              {t("projectAssets.count", { count: String(assets.length) })}
            </p>
            <div className="mt-4">
              <ProjectAssetGrid locale={locale} assets={assets} />
            </div>
          </section>
        ) : null}

        <div className="mt-6 flex flex-wrap items-center gap-x-4 gap-y-2 text-small text-muted">
          <span>
            {t("projectDetail.updated")}:{" "}
            {formatDate(project.updated_at, locale)}
          </span>
        </div>

        {isOwner ? (
          <div className="mt-6 border-t border-border pt-5">
            <ProjectActions
              locale={locale}
              slug={project.slug}
              status={project.status}
            />
          </div>
        ) : null}
      </div>
    </div>
  );
}
