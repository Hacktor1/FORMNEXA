import { Collections } from "../projects/collections";
import { FollowButton } from "../projects/following";
import { notFound } from "next/navigation";
import { ApiError } from "../../lib/api";
import { CreatorProfile } from "../creator/creator-profile";
import { ProjectCard } from "../projects/project-card";
import { EmptyState } from "../ui/empty-state";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { projectCountLabel } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";
import {
  fetchCreatorProfile,
  fetchCreatorProjectList,
  fetchMyCreator,
  getServerSession,
} from "../../lib/server-api";

export async function CreatorProfilePage({
  locale,
  slug,
}: {
  locale: Locale;
  slug: string;
}) {
  const t = getT(locale);

  let creator;
  try {
    creator = await fetchCreatorProfile(slug);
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
      const mine = await fetchMyCreator();
      isOwner = mine?.slug === creator.slug;
    } catch {
      isOwner = false;
    }
  }

  let portfolio: Awaited<
    ReturnType<typeof fetchCreatorProjectList>
  >["projects"] = [];
  let totalProjects = 0;
  try {
    const response = await fetchCreatorProjectList(slug, 12, 0);
    portfolio = response.projects;
    totalProjects = response.total;
  } catch {
    portfolio = [];
  }

  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <p className="text-small text-accent-strong">{t("creator.publicProfile")}</p>
        <p className="text-small text-muted">{t("creator.title")}</p>
      </div>
      <CreatorProfile locale={locale} creator={creator} editable={isOwner} />
        <Collections key={slug} locale={locale} creator={slug} />
      {session && !isOwner && <FollowButton key={slug} slug={slug} locale={locale} />}

      <section
        aria-labelledby="creator-portfolio"
        className="mt-10"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="creator-portfolio" className="text-h3">
            {t("creator.portfolioTitle")}
            <span className="ml-2 text-meta font-normal text-muted">
              {projectCountLabel(totalProjects, locale)}
            </span>
          </h2>
          {isOwner ? (
            <p className="text-small text-muted">
              {t("creator.portfolioOwnerNote")}
            </p>
          ) : null}
        </div>

        {portfolio.length === 0 ? (
          <div className="mt-4">
            <EmptyState
              icon={<Icon name="folder" className="h-5 w-5" />}
              title={t("creator.portfolioEmptyTitle")}
              description={t("creator.portfolioEmptyDescription")}
            />
          </div>
        ) : (
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {portfolio.map((project) => (
              <ProjectCard
                key={project.id}
                locale={locale}
                project={project}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}