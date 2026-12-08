import type { Metadata } from "next";
import { getLocaleFromHeaders } from "../lib/i18n/headers";
import { getT } from "../lib/i18n/dictionaries";
import ModelNotFound from "../components/not-found/model-not-found";

export async function generateMetadata(): Promise<Metadata> {
  const locale = await getLocaleFromHeaders();
  const t = getT(locale);

  return {
    title: t("model.notFoundTitle"),
    description: t("model.notFoundDescription"),
  };
}

export default async function NotFound() {
  const locale = await getLocaleFromHeaders();
  return <ModelNotFound locale={locale} />;
}