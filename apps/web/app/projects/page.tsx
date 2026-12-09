import type { Metadata } from "next";
import { ProjectsPage } from "../../components/pages/projects-page";
import { pageMetadata } from "../../lib/i18n/metadata";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "en",
  "/projects",
  "meta.projectsTitle",
  "meta.projectDescription",
);

export default async function ProjectsRoute({
  searchParams,
}: {
  searchParams: Promise<{ q?: string | string[]; offset?: string | string[] }>;
}) {
  return <ProjectsPage locale="en" searchParams={await searchParams} />;
}