import { ProjectForm } from "../projects/project-form";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";

export function ProjectNewPage({ locale }: { locale: Locale }) {
  const t = getT(locale);

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6">
        <p className="text-small text-accent-strong">{t("nav.workspace")}</p>
        <h1 className="text-h2 mt-1">{t("project.new")}</h1>
        <p className="text-small mt-1 text-muted">
          {t("project.emptyDescription")}
        </p>
      </div>
      <ProjectForm locale={locale} />
    </div>
  );
}