import { localizedPath } from "./i18n/routing";
import { DEFAULT_LOCALE, type Locale } from "./i18n/types";

export type ExploreContentType = "3d_model" | "image" | "mixed" | "none";
export type ExploreView = "models" | "projects";

export type ExploreHrefInput = {
  q?: string;
  category?: string;
  page?: number;
  locale?: Locale;
  view?: ExploreView;
  content_type?: ExploreContentType;
};

export function buildExploreHref({
  q,
  category,
  page = 1,
  locale = DEFAULT_LOCALE,
  view,
  content_type,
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
  if (view === "projects") {
    params.set("view", "projects");
  }
  if (content_type) {
    params.set("content_type", content_type);
  }
  if (Number.isFinite(page) && page > 1) {
    params.set("page", String(Math.floor(page)));
  }

  const query = params.toString();
  const explorePath = query ? `/explore?${query}` : "/explore";
  return localizedPath(explorePath, locale);
}