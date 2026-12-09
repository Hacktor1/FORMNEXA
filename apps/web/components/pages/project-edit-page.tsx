import { notFound, redirect } from "next/navigation";
import { ApiError, type ProjectDetail } from "../../lib/api";
import { ProjectForm } from "../projects/project-form";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { fetchOwnedProject } from "../../lib/server-api";
import { requireSession } from "../../lib/workspace-auth";

export async function ProjectEditPage({
  locale,
  slug,
}: {
  locale: Locale;
  slug: string;
}) {
  const t = getT(locale);
  await requireSession(locale, `/workspace/projects/${slug}/edit`);

  let project: ProjectDetail;
  try {
    project = await fetchOwnedProject(slug);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      redirect(localizedPath("/login", locale));
    }
    notFound();
  }

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6">
        <p className="text-small text-accent-strong">{t("nav.workspace")}</p>
        <h1 className="text-h2 mt-1">{t("project.edit")}</h1>
        <p className="text-small mt-1 text-muted">{project.title}</p>
      </div>
      <ProjectForm locale={locale} project={project} />
    </div>
  );
}