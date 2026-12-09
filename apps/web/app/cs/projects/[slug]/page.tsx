import type { Metadata } from "next";
import { ProjectDetailPage } from "../../../../components/pages/project-detail-page";
import { fetchPublicProject } from "../../../../lib/api";
import { pageMetadata } from "../../../../lib/i18n/metadata";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  try {
    const project = await fetchPublicProject(slug);
    return pageMetadata(
      "cs",
      `/projects/${slug}`,
      "project.title",
      "meta.projectDescription",
      { title: project.title, description: project.summary ?? undefined },
    );
  } catch {
    return pageMetadata(
      "cs",
      `/projects/${slug}`,
      "project.title",
      "meta.projectDescription",
    );
  }
}

export default async function ProjectRoute({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  return <ProjectDetailPage locale="cs" slug={slug} />;
}