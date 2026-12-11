import type { Metadata } from "next";
import { WorkspaceModelsPage } from "../../../../components/pages/workspace-models-page";
import { pageMetadata } from "../../../../lib/i18n/metadata";
import { requireCreatorProfile } from "../../../../lib/workspace-auth";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "cs",
  "/cs/workspace/models",
  "meta.workspaceModelsTitle",
  "meta.workspaceDescription",
);

export default async function WorkspaceModelsRoute({
  searchParams,
}: {
  searchParams: Promise<{
    status?: string | string[];
    visibility?: string | string[];
    page?: string | string[];
  }>;
}) {
  await requireCreatorProfile("cs", "/cs/workspace/models");
  return <WorkspaceModelsPage locale="cs" searchParams={searchParams} />;
}