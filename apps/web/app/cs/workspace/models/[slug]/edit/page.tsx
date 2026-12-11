import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";
import { ApiError } from "../../../../../../lib/api";
import { ModelWorkspaceEditor } from "../../../../../../components/models/model-workspace-editor";
import { ErrorState } from "../../../../../../components/ui/error-state";
import { pageMetadata } from "../../../../../../lib/i18n/metadata";
import { getT } from "../../../../../../lib/i18n/dictionaries";
import { localizedPath } from "../../../../../../lib/i18n/routing";
import { requireCreatorProfile } from "../../../../../../lib/workspace-auth";
import { fetchOwnedModel } from "../../../../../../lib/server-api";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "cs",
  "/cs/workspace/models/[slug]/edit",
  "meta.editModelTitle",
  "meta.workspaceDescription",
);

export default async function EditModelRoute({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  await requireCreatorProfile("cs", `/cs/workspace/models/${slug}/edit`);
  const locale = "cs" as const;
  const t = getT(locale);

  let model: Awaited<ReturnType<typeof fetchOwnedModel>> | null = null;
  try {
    model = await fetchOwnedModel(slug);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    if (error instanceof ApiError && error.status === 401) {
      redirect(
        `${localizedPath("/login", locale)}?next=${encodeURIComponent(
          localizedPath(`/cs/workspace/models/${slug}/edit`, locale),
        )}`,
      );
    }
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
        <ErrorState
          title={t("workspace.modelsLoadErrorTitle")}
          description={t("workspace.modelsLoadErrorDescription")}
          actionLabel={t("common.retry")}
          actionHref={localizedPath(`/cs/workspace/models/${slug}/edit`, locale)}
          locale={locale}
        />
      </div>
    );
  }

  if (!model) notFound();
  return <ModelWorkspaceEditor locale={locale} initialModel={model} />;
}