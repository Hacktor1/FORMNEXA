/**
 * Server-only API client for the FORMNEXA model library.
 *
 * `API_BASE_URL` is intentionally not exposed to the browser: this module is
 * imported by server components only. Keep `fetchModels` out of client
 * components so the internal API address never reaches the client bundle.
 */

export type LicenseInfo = {
  name: string;
  commercial_use: boolean;
  modification_allowed: boolean;
  attribution_required: boolean;
};

export type ModelCardData = {
  id: number;
  slug: string;
  title: string;
  description: string | null;
  category: string | null;
  author: string | null;
  license: LicenseInfo | null;
  thumbnail: string | null;
  preview_file: string | null;
};

export type ModelsResponse = {
  count: number;
  query: string | null;
  category: string | null;
  models: ModelCardData[];
};

const DEFAULT_LIMIT = 100;
const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

function getApiBaseUrl(): string {
  return process.env.API_BASE_URL?.trim() || DEFAULT_API_BASE_URL;
}

export async function fetchModels(
  q?: string,
  category?: string,
  limit: number = DEFAULT_LIMIT,
): Promise<ModelsResponse> {
  const params = new URLSearchParams();
  const normalizedQuery = q?.trim();
  const normalizedCategory = category?.trim();

  if (normalizedQuery) {
    params.set("q", normalizedQuery);
  }
  if (normalizedCategory) {
    params.set("category", normalizedCategory);
  }
  params.set("limit", String(limit));

  const response = await fetch(
    `${getApiBaseUrl()}/api/models?${params.toString()}`,
    {
      cache: "no-store",
      headers: { Accept: "application/json" },
    },
  );

  if (!response.ok) {
    throw new Error(`API vrátilo HTTP ${response.status}`);
  }

  return (await response.json()) as ModelsResponse;
}

export { modelCountLabel } from "./count";