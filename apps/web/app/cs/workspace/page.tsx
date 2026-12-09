import type { Metadata } from "next";
import { WorkspacePage } from "../../../components/pages/workspace-page";
import { pageMetadata } from "../../../lib/i18n/metadata";
import { requireSession } from "../../../lib/workspace-auth";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "cs",
  "/workspace",
  "meta.workspaceTitle",
  "meta.workspaceDescription",
);

export default async function WorkspaceRoute() {
  await requireSession("cs", "/workspace");
  return <WorkspacePage locale="cs" />;
}