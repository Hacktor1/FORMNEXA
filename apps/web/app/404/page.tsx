import { getLocaleFromHeaders } from "../../lib/i18n/headers";
import ModelNotFound from "../../components/not-found/model-not-found";

export default async function NotFoundPage() {
  const locale = await getLocaleFromHeaders();

  return <ModelNotFound locale={locale} />;
}