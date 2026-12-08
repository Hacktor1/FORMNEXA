import type { Metadata } from "next";
import { ModelDetailPage } from "../../../../components/pages/model-detail-page";
import { fetchModel } from "../../../../lib/api";
import { pageMetadata } from "../../../../lib/i18n/metadata";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  try {
    const model = await fetchModel(slug);
    return pageMetadata(
      "cs",
      `/models/${slug}`,
      "meta.modelTitle",
      "meta.modelDescription",
      { title: model.title, description: model.description ?? undefined },
    );
  } catch {
    return pageMetadata(
      "cs",
      `/models/${slug}`,
      "meta.modelTitle",
      "meta.modelDescription",
    );
  }
}

export default async function ModelRoute({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  return <ModelDetailPage locale="cs" params={params} />;
}