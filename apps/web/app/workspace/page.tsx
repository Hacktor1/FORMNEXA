import type { Metadata } from "next";
import { WorkspacePage } from "../../components/pages/workspace-page";
import { pageMetadata } from "../../lib/i18n/metadata";
import { requireSession } from "../../lib/workspace-auth";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "en",
  "/workspace",
  "meta.workspaceTitle",
  "meta.workspaceDescription",
);

export default async function WorkspaceRoute() {
  await requireSession("en", "/workspace");
  return <WorkspacePage locale="en" />;
}