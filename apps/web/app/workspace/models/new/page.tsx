import type { Metadata } from "next";
import { ModelWorkspaceEditor } from "../../../../components/models/model-workspace-editor";
import { pageMetadata } from "../../../../lib/i18n/metadata";
import { requireCreatorProfile } from "../../../../lib/workspace-auth";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "en",
  "/workspace/models/new",
  "meta.newModelTitle",
  "meta.workspaceDescription",
);

export default async function NewModelRoute() {
  await requireCreatorProfile("en", "/workspace/models/new");
  return <ModelWorkspaceEditor locale="en" initialModel={null} />;
}