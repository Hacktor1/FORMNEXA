export type ExploreHrefInput = {
  q?: string;
  category?: string;
  page?: number;
};

export function buildExploreHref({
  q,
  category,
  page = 1,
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
  return query ? `/explore?${query}` : "/explore";
}