import type { Metadata } from "next";
import { ModelWorkspaceEditor } from "../../../../../components/models/model-workspace-editor";
import { pageMetadata } from "../../../../../lib/i18n/metadata";
import { requireCreatorProfile } from "../../../../../lib/workspace-auth";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "cs",
  "/cs/workspace/models/new",
  "meta.newModelTitle",
  "meta.workspaceDescription",
);

export default async function NewModelRoute() {
  await requireCreatorProfile("cs", "/cs/workspace/models/new");
  return <ModelWorkspaceEditor locale="cs" initialModel={null} />;
}