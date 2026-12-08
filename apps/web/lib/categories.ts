import { buildExploreHref } from "./explore-href";
import { getT } from "./i18n/dictionaries";
import { DEFAULT_LOCALE, type Locale } from "./i18n/types";

export type Category = {
  slug: string;
  labels: Record<Locale, string>;
};

export const CATEGORIES = [
  { slug: "electronics", labels: { en: "Electronics", cs: "Elektronika" } },
  {
    slug: "mechanical-engineering",
    labels: { en: "Mechanical engineering", cs: "Strojírenství" },
  },
  { slug: "workshop", labels: { en: "Workshop", cs: "Pracovna" } },
  { slug: "home-living", labels: { en: "Home & living", cs: "Domácnost" } },
  { slug: "robotics", labels: { en: "Robotics", cs: "Robotika" } },
  { slug: "tools", labels: { en: "Tools", cs: "Nástroje" } },
] as const satisfies readonly Category[];

export function getCategory(slug: string): Category | undefined {
  return CATEGORIES.find((category) => category.slug === slug);
}

export function categoryLabel(
  slug: string | null | undefined,
  locale: Locale = DEFAULT_LOCALE,
): string {
  if (!slug) {
    return getT(locale)("categories.uncategorized");
  }
  return getCategory(slug)?.labels[locale] ?? slug;
}

export function categoryHref(
  slug: string | undefined,
  q?: string,
  locale: Locale = DEFAULT_LOCALE,
): string {
  return buildExploreHref({ q, category: slug, locale });
}