import type { Metadata } from "next";
import { CreatorProfilePage } from "../../../../components/pages/creator-profile-page";
import { fetchCreatorProfile } from "../../../../lib/api";
import { pageMetadata } from "../../../../lib/i18n/metadata";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  try {
    const creator = await fetchCreatorProfile(slug);
    return pageMetadata(
      "cs",
      `/creator/${slug}`,
      "creator.title",
      "meta.creatorDescription",
      { title: creator.display_name, description: creator.biography ?? undefined },
    );
  } catch {
    return pageMetadata(
      "cs",
      `/creator/${slug}`,
      "creator.title",
      "meta.creatorDescription",
    );
  }
}

export default async function CreatorRoute({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  return <CreatorProfilePage locale="cs" slug={slug} />;
}