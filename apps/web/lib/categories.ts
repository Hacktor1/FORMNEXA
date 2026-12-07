export type Category = {
  slug: string;
  label: string;
};

export const CATEGORIES = [
  { slug: "electronics", label: "Elektronika" },
  { slug: "mechanical-engineering", label: "Strojírenství" },
  { slug: "workshop", label: "Pracovna" },
  { slug: "home-living", label: "Domácnost" },
  { slug: "robotics", label: "Robotika" },
  { slug: "tools", label: "Nástroje" },
] as const satisfies readonly Category[];

export function getCategory(slug: string): Category | undefined {
  return CATEGORIES.find((category) => category.slug === slug);
}

export function categoryLabel(slug: string | null | undefined): string {
  if (!slug) {
    return "Bez kategorie";
  }
  return getCategory(slug)?.label ?? slug;
}

export function categoryHref(slug: string | undefined, q?: string): string {
  const params = new URLSearchParams();
  const normalizedQuery = q?.trim();

  if (normalizedQuery) {
    params.set("q", normalizedQuery);
  }
  if (slug) {
    params.set("category", slug);
  }

  const query = params.toString();
  return query ? `/explore?${query}` : "/explore";
}