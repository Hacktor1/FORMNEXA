import { notFound } from "next/navigation";
import { ApiError } from "../../lib/api";
import { CreatorProfile } from "../creator/creator-profile";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";
import { fetchCreatorProfile, fetchMyCreator } from "../../lib/server-api";
import { getServerSession } from "../../lib/server-api";

export async function CreatorProfilePage({
  locale,
  slug,
}: {
  locale: Locale;
  slug: string;
}) {
  const t = getT(locale);

  let creator;
  try {
    creator = await fetchCreatorProfile(slug);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      notFound();
    }
    throw error;
  }

  let isOwner = false;
  const session = await getServerSession();
  if (session) {
    try {
      const mine = await fetchMyCreator();
      isOwner = mine?.slug === creator.slug;
    } catch {
      isOwner = false;
    }
  }

  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <p className="text-small text-accent-strong">{t("creator.publicProfile")}</p>
        <h1 className="text-h2">{t("creator.title")}</h1>
      </div>
      <CreatorProfile locale={locale} creator={creator} editable={isOwner} />
    </div>
  );
}