import { CreatorForm } from "../creator/creator-form";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";
import { fetchMyCreator } from "../../lib/server-api";

export async function CreatorEditPage({ locale }: { locale: Locale }) {
  const t = getT(locale);
  const creator = await fetchMyCreator();

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6">
        <p className="text-small text-accent-strong">{t("nav.creatorProfile")}</p>
        <h1 className="text-h2 mt-1">
          {creator ? t("creator.editProfile") : t("creator.createFirst")}
        </h1>
        <p className="text-small mt-1 text-muted">
          {creator ? t("creator.publicProfile") : t("creator.createFirstDescription")}
        </p>
      </div>
      <CreatorForm locale={locale} initial={creator} />
    </div>
  );
}