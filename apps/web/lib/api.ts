/**
 * Server-only API client for the FORMNEXA model library.
 *
 * `API_BASE_URL` is intentionally not exposed to the browser: this module is
 * imported by server components only. Keep `fetchModels`/`fetchModel` out of
 * client components so the internal API address never reaches the client
 * bundle.
 */

export type LicenseInfo = {
  name: string;
  commercial_use: boolean;
  modification_allowed: boolean;
  attribution_required: boolean;
  source_url: string | null;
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

export type ModelFileData = {
  id: number;
  filename: string;
  format: string;
  size: number;
  created_at: string | null;
};

export type Model3DPreview = {
  supported_formats: string[];
  format: string | null;
  url: string | null;
};

export type ModelDetail = ModelCardData & {
  files: ModelFileData[];
  preview3d: Model3DPreview;
  created_at: string | null;
  updated_at: string | null;
  visibility: string;
};

export type ModelsResponse = {
  count: number;
  total: number;
  limit: number;
  offset: number;
  query: string | null;
  category: string | null;
  models: ModelCardData[];
};

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const DEFAULT_LIMIT = 100;
const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

function getApiBaseUrl(): string {
  return process.env.API_BASE_URL?.trim() || DEFAULT_API_BASE_URL;
}

export async function fetchModels(
  q?: string,
  category?: string,
  limit: number = DEFAULT_LIMIT,
  offset: number = 0,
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
  params.set("offset", String(offset));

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

export async function fetchModel(slug: string): Promise<ModelDetail> {
  const response = await fetch(
    `${getApiBaseUrl()}/api/models/${encodeURIComponent(slug)}`,
    {
      cache: "no-store",
      headers: { Accept: "application/json" },
    },
  );

  if (!response.ok) {
    throw new ApiError(response.status, `API vrátilo HTTP ${response.status}`);
  }

  return (await response.json()) as ModelDetail;
}

export { modelCountLabel } from "./count";