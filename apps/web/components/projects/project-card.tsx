import Link from "next/link";
import { Badge } from "../ui/badge";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { formatDate } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";
import type { ProjectSummary } from "../../lib/api";

export function ProjectCard({
  locale,
  project,
  owned = false,
}: {
  locale: Locale;
  project: ProjectSummary;
  owned?: boolean;
}) {
  const t = getT(locale);
  const publicHref = localizedPath(`/projects/${project.slug}`, locale);
  const editHref = localizedPath(`/workspace/projects/${project.slug}/edit`, locale);
  const discoverable = project.visibility === "public" || project.visibility === "unlisted";

  return (
    <article className="flex h-full flex-col rounded-xl border border-border bg-surface p-5 shadow-sm transition-colors hover:border-border-strong">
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

      <h3 className="text-h3 mt-3">
        <Link
          href={owned ? editHref : publicHref}
          className="rounded-sm hover:underline"
        >
          {project.title}
        </Link>
      </h3>

      {project.summary ? (
        <p className="text-small mt-1 text-muted">{project.summary}</p>
      ) : (
        <p className="text-small mt-1 text-faint">{t("project.summaryHint")}</p>
      )}

      <div className="mt-4 flex items-center gap-2 text-small text-muted">
        <Icon name="user" className="h-4 w-4 shrink-0" />
        <Link
          href={localizedPath(`/creator/${project.creator.slug}`, locale)}
          className="truncate hover:underline"
        >
          {project.creator.display_name}
        </Link>
        <span aria-hidden="true">·</span>
        <span>{formatDate(project.updated_at, locale)}</span>
      </div>

      <div className="mt-auto flex flex-wrap items-center gap-2 pt-5">
        {owned ? (
          <Link
            href={editHref}
            className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
          >
            <Icon name="pencil" className="h-4 w-4" />
            {t("workspace.edit")}
          </Link>
        ) : null}
        {owned && (
          <Link href={publicHref} prefetch={false} className="rounded px-2 py-1.5 text-accent-strong hover:underline focus-visible:outline-accent">
            {t("workspace.preview")}
          </Link>
        )}
        {owned && !discoverable ? (
          <span className="text-xs text-faint">{t("project.draftHint")}</span>
        ) : null}
      </div>
    </article>
  );
}