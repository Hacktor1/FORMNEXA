import { ButtonLink } from "../ui/button-link";
import { EmptyState } from "../ui/empty-state";
import { Icon } from "../ui/icon";
import { CreatorProfile } from "../creator/creator-profile";
import { ProjectActions } from "../projects/project-actions";
import { ProjectCard } from "../projects/project-card";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { projectCountLabel } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";
import { fetchMyCreator, fetchMyProjects } from "../../lib/server-api";

export async function WorkspacePage({ locale }: { locale: Locale }) {
  const t = getT(locale);
  const creator = await fetchMyCreator();
  const projects = creator ? await fetchMyProjects() : { total: 0, projects: [] };

  if (!creator) {
    return (
      <div className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="mb-6">
          <p className="text-small text-accent-strong">{t("nav.workspace")}</p>
          <h1 className="text-h2 mt-1">{t("project.workspaceTitle")}</h1>
        </div>
        <EmptyState
          icon={<Icon name="user" className="h-5 w-5" />}
          title={t("creator.createFirst")}
          description={t("creator.createFirstDescription")}
          action={
            <ButtonLink href={localizedPath("/creator/edit", locale)} variant="primary">
              {t("creator.createFirstAction")}
            </ButtonLink>
          }
        />
      </div>
    );
  }

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-small text-accent-strong">{t("nav.workspace")}</p>
          <h1 className="text-h2 mt-1">{t("project.workspaceTitle")}</h1>
          <p className="text-small mt-1 text-muted">{t("workspace.subtitle")}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <ButtonLink href={localizedPath("/creator/edit", locale)} variant="secondary" size="sm">
            {t("workspace.editProfile")}
          </ButtonLink>
          <ButtonLink href={localizedPath("/workspace/projects/new", locale)} variant="primary" size="sm">
            <Icon name="plus" className="h-4 w-4" />
            {t("workspace.newProject")}
          </ButtonLink>
        </div>
      </div>

      <div className="mt-6">
        <CreatorProfile locale={locale} creator={creator} editable />
      </div>

      <div className="mt-8 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-h3">{t("project.workspaceTitle")}</h2>
          <p className="text-small mt-1 text-muted">
            {projectCountLabel(projects.total, locale)}
          </p>
        </div>
      </div>

      {projects.projects.length === 0 ? (
        <div className="mt-4">
          <EmptyState
            icon={<Icon name="folder" className="h-5 w-5" />}
            title={t("project.emptyTitle")}
            description={t("project.emptyDescription")}
            action={
              <ButtonLink href={localizedPath("/workspace/projects/new", locale)} variant="primary">
                <Icon name="plus" className="h-4 w-4" />
                {t("project.emptyAction")}
              </ButtonLink>
            }
          />
        </div>
      ) : (
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {projects.projects.map((project) => (
            <div key={project.id} className="flex flex-col rounded-xl border border-border bg-surface p-4">
              <ProjectCard locale={locale} project={project} owned />
              <ProjectActions
                locale={locale}
                slug={project.slug}
                status={project.status}
              />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}