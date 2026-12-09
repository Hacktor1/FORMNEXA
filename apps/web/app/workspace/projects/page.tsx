import type { Metadata } from "next";
import { WorkspaceProjectsPage } from "../../../components/pages/workspace-projects-page";
import { pageMetadata } from "../../../lib/i18n/metadata";
import { requireSession } from "../../../lib/workspace-auth";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "en",
  "/workspace/projects",
  "meta.workspaceProjectsTitle",
  "meta.workspaceDescription",
);

export default async function WorkspaceProjectsRoute({
  searchParams,
}: {
  searchParams: Promise<{
    status?: string | string[];
    visibility?: string | string[];
    page?: string | string[];
  }>;
}) {
  await requireSession("en", "/workspace/projects");
  return <WorkspaceProjectsPage locale="en" searchParams={searchParams} />;
}