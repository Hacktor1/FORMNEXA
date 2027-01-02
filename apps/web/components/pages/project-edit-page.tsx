import Link from "next/link";
import { PartStudio } from "../projects/part-studio";
import { GuideEditor } from "../projects/build-guide";
import { BoardEditor } from "../projects/hardware";
import { ProjectReleases } from "../projects/project-releases";
import { notFound, redirect } from "next/navigation";
import { ImportFiles } from "../projects/import-files";
import { ApiError, fetchPublicProject, type ProjectAsset, type ProjectDetail } from "../../lib/api";
import { ProjectForm } from "../projects/project-form";
import { ProjectAssetManager } from "../projects/project-asset-manager";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import {
  fetchOwnedProject,
  fetchOwnedProjectAssets,
} from "../../lib/server-api";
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

  let assets: ProjectAsset[] = [];
  try {
    assets = (await fetchOwnedProjectAssets(slug)).assets;
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      notFound();
    }
    throw error;
  }

  const pinned = project.lineage?.at(-1);
  const source = pinned && project.status === "draft" && project.visibility === "private"
    ? await fetchPublicProject(pinned.slug).catch(() => null) : null;
  const release = source?.releases?.find((entry) => entry.number === pinned?.number);

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6">
        <p className="text-small text-accent-strong">{t("nav.workspace")}</p>
        <h1 className="text-h2 mt-1">{t("project.edit")}</h1>
        <p className="text-small mt-1 text-muted">{project.title}</p>
      </div>
      {project.status === "draft" && (
        <details className="my-4 rounded-xl border border-border bg-surface p-4 text-sm">
          <summary className="cursor-pointer font-semibold">{locale === "cs" ? "Jak vydat první verzi" : "How to release a project"}</summary>
          <ol className="mt-3 list-decimal space-y-3 pl-5 text-muted">
            <li>{locale === "cs" ? "Ve Studiu uložte soukromou kopii. Přidejte STL do konceptu nebo nahrajte exportovaný GLB. " : "Save a private Studio copy. Add STL to the draft or upload the exported GLB. "}
              <a className="text-accent-strong underline" href="#project-assets-title">{locale === "cs" ? "Zkontrolovat soubory" : "Check project files"}</a>
            </li>
            <li><a href="#project-settings" className="text-accent-strong underline">{locale === "cs" ? "Zkontrolovat licenci a viditelnost" : "Review license and visibility"}</a>
              {locale === "cs" ? ". Pro veřejnou verzi vyberte Veřejné. Uložením změn se vrátíte do pracovního prostoru. Neuložené úpravy Studia se ztratí." : ". Choose Public for a public release. Saving returns to your workspace. Unsaved Studio edits will be lost."}
            </li>
            <li>{locale === "cs" ? "Na kartě projektu otevřete Náhled. Ověřte obsah a viditelnost a teprve potom zvolte Zveřejnit." : "Open Preview on the project card. Check the content and audience before choosing Publish."}</li>
          </ol>
          <Link href={localizedPath("/projects/"+project.slug,locale)} prefetch={false} className="mt-3 inline-block text-accent-strong hover:underline">{locale === "cs" ? "Náhled uloženého konceptu" : "Preview saved draft"}</Link>
        </details>
      )}
      <ProjectReleases project={project} locale={locale} signedIn manage />
      <p className="my-4 text-sm text-muted">{t("release.warning")}</p>
      <PartStudio key={project.id} projectId={project.id} draft={project.status==="draft"} slug={project.slug} locale={locale} />
      <BoardEditor project={project} locale={locale} />
      <GuideEditor key={JSON.stringify(project.guide)} project={project} locale={locale} />
      <div id="project-settings" className="scroll-mt-24" tabIndex={-1}><ProjectForm locale={locale} project={project} /></div>
      {release && <ImportFiles locale={locale} source={release} slug={slug} assets={assets} />}
      <ProjectAssetManager
        key={assets.map((file) => file.id).join("-")}
        locale={locale}
        slug={project.slug}
        initialAssets={assets}
      />
    </div>
  );
}
