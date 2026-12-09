import type { Metadata } from "next";
import { ProjectEditPage } from "../../../../../../components/pages/project-edit-page";
import { pageMetadata } from "../../../../../../lib/i18n/metadata";
import { requireSession } from "../../../../../../lib/workspace-auth";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "cs",
  "/workspace/projects/[slug]/edit",
  "meta.editProjectTitle",
  "meta.workspaceDescription",
);

export default async function EditProjectRoute({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  await requireSession("cs", `/workspace/projects/${slug}/edit`);
  return <ProjectEditPage locale="cs" slug={slug} />;
}