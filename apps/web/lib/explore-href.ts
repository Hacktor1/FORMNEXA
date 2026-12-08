import { localizedPath } from "./i18n/routing";
import { DEFAULT_LOCALE, type Locale } from "./i18n/types";

export type ExploreHrefInput = {
  q?: string;
  category?: string;
  page?: number;
  locale?: Locale;
};

export function buildExploreHref({
  q,
  category,
  page = 1,
  locale = DEFAULT_LOCALE,
}: ExploreHrefInput = {}): string {
  const params = new URLSearchParams();
  const normalizedQuery = q?.trim();
  const normalizedCategory = category?.trim();

  if (normalizedQuery) {
    params.set("q", normalizedQuery);
  }
  if (normalizedCategory) {
    params.set("category", normalizedCategory);
  }
  if (Number.isFinite(page) && page > 1) {
    params.set("page", String(Math.floor(page)));
  }

  const query = params.toString();
  const explorePath = query ? `/explore?${query}` : "/explore";
  return localizedPath(explorePath, locale);
}