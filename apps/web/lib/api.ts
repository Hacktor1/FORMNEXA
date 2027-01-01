/**
 * Server-side API client for the FORMNEXA model library and creator/project
 * surfaces.
 *
 * `API_BASE_URL` is intentionally not exposed to the browser: this module is
 * imported by server components only. Public reads need no cookie; authenticated
 * reads/mutations pass the incoming session cookie and CSRF token through
 * `apiRequest`. `server-api.ts` owns that cookie handling.
 */

export type LicenseInfo = {
  name: string;
  commercial_use: boolean | null;
  modification_allowed: boolean | null;
  attribution_required: boolean | null;
  source_url: string | null;
};

export type ModelCardData = {
  id: number;
  slug: string;
  title: string;
  description: string | null;
  category: string | null;
  author: string | null;
  author_slug?: string | null;
  license: LicenseInfo | null;
  thumbnail: string | null;
  preview_file: string | null;
};

export type ModelStatus = "draft" | "published";
export type ModelVisibility = "private" | "unlisted" | "public";
export type ModelPurpose = "primary" | "source" | "preview";

export type ModelFileData = {
  id: number;
  filename: string;
  format: string;
  size: number;
  created_at: string | null;
  download_url: string | null;
  preview_url: string | null;
};

export type ModelFileSummary = {
  scan_state?: string;
  id: number;
  filename: string;
  format: string;
  mime_type: string | null;
  size: number;
  purpose: ModelPurpose;
  is_current: boolean;
  superseded_at: string | null;
  created_at: string | null;
  download_url: string | null;
  preview_url: string | null;
};

export type Model3DPreview = {
  supported_formats: string[];
  format: string | null;
  url: string | null;
};

export type ModelDetail = ModelCardData & {
  status: ModelStatus;
  visibility: ModelVisibility;
  files: ModelFileData[];
  preview3d: Model3DPreview;
  created_at: string | null;
  updated_at: string | null;
};

export type ModelSummary = ModelCardData & {
  status: ModelStatus;
  visibility: ModelVisibility;
  author_slug: string | null;
  created_at: string | null;
  updated_at: string | null;
};

export type OwnerModelDetail = Omit<ModelDetail, "files"> & {
  files: ModelFileSummary[];
};

export type ModelListResponse = {
  count: number;
  total: number;
  limit: number;
  offset: number;
  query: string | null;
  category: string | null;
  models: ModelSummary[];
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

export type CreatorProfile = {
  slug: string;
  display_name: string;
  biography: string | null;
  profile_image_url: string | null;
  website: string | null;
  created_at: string | null;
  updated_at: string | null;
};

export type CreatorSummary = {
  slug: string;
  display_name: string;
};

export type ProjectStatus = "draft" | "published";
export type ProjectVisibility = "private" | "unlisted" | "public";

export type ProjectCategorySummary = {
  slug: string;
  name: string;
};

export type ProjectSummary = {
  id: number;
  slug: string;
  title: string;
  summary: string | null;
  status: ProjectStatus;
  visibility: ProjectVisibility;
  creator: CreatorSummary;
  category: ProjectCategorySummary | null;
  license: LicenseInfo | null;
  created_at: string | null;
  updated_at: string | null;
};

export type Placement = { description?: string; specs?: string; substitute?: string; datasheet?: string; lifecycle?: "unknown"|"active"|"nrnd"|"obsolete"; references: string; part: string; quantity: number; manufacturer: string; dnp: boolean };
export type BuildStep = {title:string; text:string; tools:string; safety:string; references:string; minutes:number};
export type Guide = {level:"beginner"|"intermediate"|"advanced"; revision:string; steps:BuildStep[]};
export type Hardware = { firmware_revision?: string; revision: string; pcb: string; firmware: string; target: string; documentation: string; parts: Placement[] };
export type ProjectRelease = {
  hardware?: Hardware | null;
  guide?: Guide | null;
  deprecated?: boolean;
  note?: string;
  restored_from?: number | null;
  number: number;
  released_at: string;
  title: string;
  summary: string | null;
  description: string | null;
  creator: CreatorSummary;
  license: LicenseInfo | null;
  files: { filename: string; size: number; sha256: string; download_url?: string | null }[];
  can_fork: boolean;
};

export type ProjectDetail = ProjectSummary & {
  hardware?: Hardware | null;
  guide?: Guide | null;
  releases?: ProjectRelease[];
  lineage?: (Pick<ProjectRelease, "number" | "title" | "creator" | "license"> & { slug: string })[];
  description: string | null;
};

export type ProjectListResponse = {
  count: number;
  total: number;
  limit: number;
  offset: number;
  query: string | null;
  creator: string | null;
  category: string | null;
  content_type: "3d_model" | "image" | "mixed" | "none" | null;
  sort: "created" | "updated" | "relevance" | null;
  projects: ProjectSummary[];
};

export type CatalogCategory = {
  id: number;
  slug: string;
  name: string;
  parent_id: number | null;
};

export type CatalogLicense = LicenseInfo & { id: number };

export type CatalogResponse = {
  categories: CatalogCategory[];
  licenses: CatalogLicense[];
};

export type WorkspaceCounts = {
  total: number;
  drafts: number;
  published: number;
  private: number;
  unlisted: number;
  public: number;
};

export type WorkspaceResponse = {
  activity?: Record<"releases" | "forks" | "threads" | "contributions", number>;
  counts: WorkspaceCounts;
  recent: ProjectSummary[];
};

export type AssetType = "3d_model" | "image" | "pcb" | "firmware";
export type AssetFormat = "hex" | "kicad_sch" | "kicad_mod" | "kicad_pcb" | "stl" | "3mf" | "glb" | "jpg" | "png" | "webp";

export type ProjectAsset = {
  scan_state?: string;
  archived?: boolean;
  can_archive?: boolean;
  id: number;
  filename: string;
  display_name: string | null;
  description: string | null;
  asset_type: AssetType;
  format: AssetFormat;
  mime_type: string;
  size_bytes: number;
  sha256: string;
  sort_order: number;
  created_at: string;
  download_url: string;
  preview_url: string | null;
  project_slug: string;
  is_public?: boolean;
};

export type ProjectAssetList = {
  assets: ProjectAsset[];
};

export type MeSession = {
  authenticated: boolean;
  user?: {
    id: number;
    email: string;
    display_name: string;
    email_verified: boolean;
    is_active: boolean;
    created_at: string | null;
  };
  csrf_token?: string;
  session_id?: string;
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

export function getApiBaseUrl(): string {
  return process.env.API_BASE_URL?.trim() || DEFAULT_API_BASE_URL;
}

type RequestOptions = RequestInit & {
  cookieHeader?: string;
  csrfToken?: string;
};

export async function apiRequest<T>(
  path: string,
  init: RequestOptions = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.cookieHeader) {
    headers.set("Cookie", init.cookieHeader);
  }
  if (
    init.method &&
    init.method !== "GET" &&
    init.method !== "HEAD" &&
    !headers.has("X-CSRF-Token") &&
    init.csrfToken
  ) {
    headers.set("X-CSRF-Token", init.csrfToken);
  }

  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    body:
      init.body === undefined
        ? undefined
        : typeof init.body === "string" ||
            init.body instanceof FormData ||
            init.body instanceof URLSearchParams
          ? init.body
          : JSON.stringify(init.body),
    headers,
    cache: "no-store",
  });

  if (!response.ok) {
    let detail = `API vrátilo HTTP ${response.status}`;
    try {
      const payload = (await response.json()) as { detail?: unknown };
      if (typeof payload.detail === "string") {
        detail = payload.detail;
      }
    } catch {
      // Non-JSON error body; keep the status.
    }
    throw new ApiError(response.status, detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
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

  return apiRequest<ModelsResponse>(`/api/models?${params.toString()}`);
}

export async function fetchModel(slug: string): Promise<ModelDetail> {
  return apiRequest<ModelDetail>(`/api/models/${encodeURIComponent(slug)}`);
}

export async function fetchCreatorProfile(
  slug: string,
): Promise<CreatorProfile> {
  return apiRequest<CreatorProfile>(
    `/api/creators/${encodeURIComponent(slug)}`,
  );
}

export async function fetchPublicProject(slug: string): Promise<ProjectDetail> {
  return apiRequest<ProjectDetail>(`/api/projects/${encodeURIComponent(slug)}`);
}

export type PublicProjectFilters = {
  query?: string;
  category?: string;
  contentType?: "3d_model" | "image" | "mixed" | "none";
  sort?: "created" | "updated" | "relevance";
  limit: number;
  offset: number;
};

export async function fetchPublicProjects(
  filters: PublicProjectFilters,
): Promise<ProjectListResponse> {
  const params = new URLSearchParams();
  if (filters.query) params.set("q", filters.query);
  if (filters.category) params.set("category", filters.category);
  if (filters.contentType) params.set("content_type", filters.contentType);
  if (filters.sort) params.set("sort", filters.sort);
  params.set("limit", String(filters.limit));
  params.set("offset", String(filters.offset));
  return apiRequest<ProjectListResponse>(`/api/projects?${params.toString()}`);
}

export async function fetchCreatorProjectList(
  slug: string,
  limit: number,
  offset: number,
): Promise<ProjectListResponse> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  return apiRequest<ProjectListResponse>(
    `/api/creators/${encodeURIComponent(slug)}/projects?${params.toString()}`,
  );
}

export { modelCountLabel } from "./count";
