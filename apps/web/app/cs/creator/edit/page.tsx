import type { Metadata } from "next";
import { CreatorEditPage } from "../../../../components/pages/creator-edit-page";
import { pageMetadata } from "../../../../lib/i18n/metadata";
import { requireSession } from "../../../../lib/workspace-auth";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "cs",
  "/creator/edit",
  "meta.creatorTitle",
  "meta.workspaceDescription",
);

export default async function CreatorEditRoute() {
  await requireSession("cs", "/creator/edit");
  return <CreatorEditPage locale="cs" />;
}