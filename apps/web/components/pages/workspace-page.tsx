import { Inbox } from "../projects/inbox";
import { Collections } from "../projects/collections";
import { Following } from "../projects/following";
import Link from "next/link";
import { Badge } from "../ui/badge";
import { ButtonLink } from "../ui/button-link";
import { EmptyState } from "../ui/empty-state";
import { ErrorState } from "../ui/error-state";
import { Icon } from "../ui/icon";
import { ProjectCard } from "../projects/project-card";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { ApiError, type CreatorProfile, type WorkspaceResponse } from "../../lib/api";
import { fetchMyCreator, fetchWorkspace } from "../../lib/server-api";

export async function WorkspacePage({ locale }: { locale: Locale }) {
  const t = getT(locale);
  let myCreator: CreatorProfile | null = null;
  let workspace: WorkspaceResponse | null = null;
  let authError = false;
  let loadError = false;

  try {
    const [creator, data] = await Promise.all([
      fetchMyCreator(),
      fetchWorkspace(),
    ]);
    myCreator = creator;
    workspace = data;
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) authError = true;
    else loadError = true;
  }

  if (authError) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
        <ErrorState
          title={t("workspace.loginRequired")}
          description={t("workspace.errorDescription")}
          actionLabel={t("workspace.loginAction")}
          actionHref={localizedPath("/login", locale)}
        />
      </div>
    );
  }

  if (loadError || !workspace) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
        <ErrorState
          title={t("workspace.errorTitle")}
          description={t("workspace.errorDescription")}
          actionLabel={t("common.retry")}
          actionHref={localizedPath("/workspace", locale)}
        />
      </div>
    );
  }

  if (!myCreator) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
        <p className="text-eyebrow">{t("workspace.title")}</p>
        <Inbox locale={locale} />
        <Following locale={locale} />
        <Collections locale={locale} />
        <EmptyState
          icon={<Icon name="user" className="h-5 w-5" />}
          title={t("workspace.noCreatorTitle")}
          description={t("workspace.noCreatorDescription")}
          action={
            <ButtonLink href={localizedPath("/creator/edit", locale)} variant="primary">
              {t("workspace.noCreatorAction")}
            </ButtonLink>
          }
        />
      </div>
    );
  }

  const creatorName = myCreator.display_name;
  const creatorSlug = myCreator?.slug ?? "";

  const counts = workspace.counts;
  const cs = locale === "cs";
  const metrics = [
    ["releases", cs ? "Vydání" : "Releases"],
    ["forks", cs ? "Veřejné forky ostatních" : "Public forks by others"],
    ["threads", cs ? "Vlákna diskuse" : "Discussion threads"],
    ["contributions", cs ? "Z toho návrhy, opravy a překlady" : "Of which suggestions, corrections and translations"],
  ] as const;
  const recent = workspace.recent;

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-h1">{t("workspace.title")}</h1>
          <p className="mt-2 text-sm text-muted">
            {creatorName}
            {creatorSlug ? ` · @${creatorSlug}` : null}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            href={localizedPath("/workspace/models/new", locale)}
            className="inline-flex h-10 items-center gap-2 rounded-md bg-accent px-4 text-sm font-medium text-background transition-colors hover:bg-accent-strong"
          >
            <Icon name="cube" className="h-4 w-4" />
            {t("workspace.newModel")}
          </Link>
          <Link
            href={localizedPath("/workspace/projects/new", locale)}
            className="inline-flex h-10 items-center gap-2 rounded-md bg-accent px-4 text-sm font-medium text-background transition-colors hover:bg-accent-strong"
          >
            <Icon name="plus" className="h-4 w-4" />
            {t("workspace.newProject")}
          </Link>
          <Link
            href={localizedPath("/workspace/projects", locale)}
            className="inline-flex h-10 items-center gap-2 rounded-md border border-border px-4 text-sm font-medium text-foreground transition-colors hover:bg-surface-2"
          >
            <Icon name="grid" className="h-4 w-4" />
            {t("workspace.projectsLink")}
          </Link>
          <Link
            href={localizedPath("/workspace/models", locale)}
            className="inline-flex h-10 items-center gap-2 rounded-md border border-border px-4 text-sm font-medium text-foreground transition-colors hover:bg-surface-2"
          >
            <Icon name="cube" className="h-4 w-4" />
            {t("workspace.manageModels")}
          </Link>
          {creatorSlug ? (
            <Link
              href={localizedPath(`/creator/${creatorSlug}`, locale)}
              className="inline-flex h-10 items-center gap-2 rounded-md border border-border px-4 text-sm font-medium text-foreground transition-colors hover:bg-surface-2"
            >
              <Icon name="user" className="h-4 w-4" />
              {t("workspace.viewPublic")}
            </Link>
          ) : null}
        </div>
      </div>

      <section
        aria-labelledby="workspace-counts"
        className="mt-8 rounded-2xl border border-border bg-surface p-6 shadow-sm"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="workspace-counts" className="text-h3">
            {t("workspace.countsTitle")}
          </h2>
          <Badge tone="neutral">
            {t("workspace.total")}
          </Badge>
        </div>

        <dl className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
          <div className="rounded-lg border border-border bg-surface-2 p-4">
            <dt className="text-xs text-muted">{t("workspace.total")}</dt>
            <dd className="mt-1 text-2xl font-semibold tabular-nums">
              {counts.total}
            </dd>
          </div>
          <div className="rounded-lg border border-border bg-surface-2 p-4">
            <dt className="text-xs text-muted">{t("workspace.drafts")}</dt>
            <dd className="mt-1 text-2xl font-semibold tabular-nums">
              {counts.drafts}
            </dd>
          </div>
          <div className="rounded-lg border border-border bg-surface-2 p-4">
            <dt className="text-xs text-muted">{t("workspace.published")}</dt>
            <dd className="mt-1 text-2xl font-semibold tabular-nums">
              {counts.published}
            </dd>
          </div>
          <div className="rounded-lg border border-border bg-surface-2 p-4">
            <dt className="text-xs text-muted">{t("workspace.private")}</dt>
            <dd className="mt-1 text-2xl font-semibold tabular-nums">
              {counts.private}
            </dd>
          </div>
          <div className="rounded-lg border border-border bg-surface-2 p-4">
            <dt className="text-xs text-muted">{t("workspace.unlisted")}</dt>
            <dd className="mt-1 text-2xl font-semibold tabular-nums">
              {counts.unlisted}
            </dd>
          </div>
          <div className="rounded-lg border border-border bg-surface-2 p-4">
            <dt className="text-xs text-muted">{t("workspace.public")}</dt>
            <dd className="mt-1 text-2xl font-semibold tabular-nums">
              {counts.public}
            </dd>
          </div>
        </dl>
      </section>

      {workspace.activity && (
        <section aria-labelledby="public-activity" className="mt-6 rounded-2xl border border-border bg-surface p-6">
          <h2 id="public-activity" className="text-h3">{cs ? "Aktivita veřejných projektů" : "Public project activity"}</h2>
          <p className="mt-1 text-sm text-muted">{cs ? "Aktuální součty bez sledování návštěvníků." : "Current totals without visitor tracking."}</p>
          <dl className="mt-4 grid grid-cols-2 gap-4 lg:grid-cols-4">
            {metrics.map(([key, label]) => (
              <div key={key} className="flex flex-col-reverse justify-end gap-1">
                <dt className="text-sm text-muted">{label}</dt>
                <dd className="text-2xl font-semibold tabular-nums">{workspace.activity?.[key]}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}

      <Inbox locale={locale} />
      <Following locale={locale} />
        <Collections locale={locale} />
      <section
        aria-labelledby="workspace-recent"
        className="mt-8 rounded-2xl border border-border bg-surface p-6 shadow-sm"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="workspace-recent" className="text-h3">
            {t("workspace.recentTitle")}
          </h2>
          <Link
            href={localizedPath("/workspace/projects", locale)}
            className="text-sm font-medium text-accent-strong hover:underline"
          >
            {t("workspace.manageProjects")}
          </Link>
        </div>

        {recent.length === 0 ? (
          <div className="mt-4">
            <EmptyState
              icon={<Icon name="folder" className="h-5 w-5" />}
              title={t("workspace.recentEmpty")}
              description={t("workspace.newProjectHint")}
              action={
                <Link
                  href={localizedPath("/workspace/projects/new", locale)}
                  className="inline-flex h-9 items-center gap-2 rounded-md border border-border px-3 text-sm font-medium text-foreground transition-colors hover:bg-surface-2"
                >
                  <Icon name="plus" className="h-4 w-4" />
                  {t("workspace.newProject")}
                </Link>
              }
            />
          </div>
        ) : (
          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {recent.map((project) => (
              <ProjectCard
                key={project.id}
                locale={locale}
                project={project}
                owned
              />
            ))}
          </div>
        )}
      </section>

      <div className="mt-6 flex flex-wrap items-center gap-3 text-small text-muted">
        <Icon name="check" className="h-4 w-4 text-success" />
        <span>
          {t("workspace.permissionsHint", {
            owner: creatorName,
          })}
        </span>
        {recent.length > 0 ? (
          <Link
            href={localizedPath(`/projects/${recent[0].slug}`, locale)}
            className="text-accent-strong hover:underline"
          >
            {t("workspace.preview")}
          </Link>
        ) : null}
      </div>
    </div>
  );
}