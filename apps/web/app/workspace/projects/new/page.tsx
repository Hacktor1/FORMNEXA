import type { Metadata } from "next";
import { ProjectNewPage } from "../../../../components/pages/project-new-page";
import { pageMetadata } from "../../../../lib/i18n/metadata";
import { requireCreatorProfile } from "../../../../lib/workspace-auth";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "en",
  "/workspace/projects/new",
  "meta.newProjectTitle",
  "meta.workspaceDescription",
);

export default async function NewProjectRoute() {
  await requireCreatorProfile("en", "/workspace/projects/new");
  return <ProjectNewPage locale="en" />;
}