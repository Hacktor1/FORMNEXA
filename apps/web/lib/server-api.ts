/**
 * Server-side API client for the FORMNEXA model library and creator/project
 * surfaces.
 *
 * Server components cannot read the browser cookie automatically, so this
 * module forwards the incoming session cookie to the API and attaches the
 * session CSRF token for mutations. It never accepts an owner id from the
 * client; ownership is derived from the authenticated session by the API.
 */
import { cookies } from "next/headers";
import {
  ApiError,
  apiRequest,
  type CreatorProfile,
  type ModelListResponse,
  type ModelFileSummary,
  type OwnerModelDetail,
  type ProjectAssetList,
  type ProjectDetail,
  type ProjectListResponse,
  type ProjectStatus,
  type ProjectVisibility,
  type WorkspaceResponse,
} from "./api";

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

function apiBaseUrl(): string {
  return process.env.API_BASE_URL?.trim() || "http://127.0.0.1:8000";
}

async function sessionFor(cookieHeader: string): Promise<MeSession | null> {
  if (!cookieHeader) {
    return null;
  }
  const response = await fetch(`${apiBaseUrl()}/api/auth/session`, {
    headers: { Cookie: cookieHeader },
    cache: "no-store",
  });
  if (!response.ok) {
    return null;
  }
  const session = (await response.json()) as MeSession;
  return session.authenticated ? session : null;
}

export async function getServerSession(): Promise<MeSession | null> {
  const cookieHeader = (await cookies()).toString();
  return sessionFor(cookieHeader);
}

async function requireSession(): Promise<{
  cookieHeader: string;
  csrfToken: string;
}> {
  const cookieHeader = (await cookies()).toString();
  const session = await sessionFor(cookieHeader);
  if (!session?.csrf_token) {
    throw new ApiError(401, "Not authenticated");
  }
  return { cookieHeader, csrfToken: session.csrf_token };
}

export async function serverApi<T>(
  path: string,
  init: { method?: "GET" | "POST" | "PATCH" | "DELETE"; body?: unknown } = {},
): Promise<T> {
  const { cookieHeader, csrfToken } = await requireSession();
  return apiRequest<T>(path, {
    method: init.method ?? "GET",
    body: init.body as BodyInit | undefined,
    cookieHeader,
    csrfToken,
    headers:
      init.body !== undefined
        ? { "Content-Type": "application/json" }
        : undefined,
  });
}

export async function fetchMyCreator(): Promise<CreatorProfile | null> {
  try {
    return await serverApi<CreatorProfile>("/api/creators/me");
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return null;
    }
    throw error;
  }
}

export async function fetchMyProjects(
  limit = 20,
  offset = 0,
  filters: {
    status?: ProjectStatus;
    visibility?: ProjectVisibility;
  } = {},
): Promise<ProjectListResponse> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  if (filters.status) params.set("status", filters.status);
  if (filters.visibility) params.set("visibility", filters.visibility);
  return serverApi<ProjectListResponse>(
    `/api/projects/me?${params.toString()}`,
  );
}

export async function fetchOwnedProject(slug: string): Promise<ProjectDetail> {
  return serverApi<ProjectDetail>(
    `/api/projects/me/${encodeURIComponent(slug)}`,
  );
}

export async function fetchMyModels(
  limit = 20,
  offset = 0,
  filters: {
    status?: "draft" | "published";
    visibility?: "private" | "unlisted" | "public";
  } = {},
): Promise<ModelListResponse> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  if (filters.status) params.set("status", filters.status);
  if (filters.visibility) params.set("visibility", filters.visibility);
  return serverApi<ModelListResponse>(`/api/models/me?${params.toString()}`);
}

export async function fetchOwnedModel(slug: string): Promise<OwnerModelDetail> {
  return serverApi<OwnerModelDetail>(
    `/api/models/me/${encodeURIComponent(slug)}`,
  );
}

export async function fetchOwnedModelFiles(
  slug: string,
): Promise<ModelFileSummary[]> {
  return serverApi<ModelFileSummary[]>(
    `/api/models/me/${encodeURIComponent(slug)}/files`,
  );
}

export async function fetchOwnedProjectAssets(
  slug: string,
): Promise<ProjectAssetList> {
  return serverApi<ProjectAssetList>(
    `/api/projects/me/${encodeURIComponent(slug)}/assets`,
  );
}

export async function fetchPublicProjects(
  filters: {
    query?: string;
    category?: string;
    contentType?: "3d_model" | "image" | "mixed" | "none";
    sort?: "created" | "updated" | "relevance";
    limit: number;
    offset: number;
  },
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

export async function fetchWorkspace(): Promise<WorkspaceResponse> {
  return serverApi<WorkspaceResponse>("/api/workspace");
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

export async function fetchPublicProject(slug: string): Promise<ProjectDetail> {
  return apiRequest<ProjectDetail>(`/api/projects/${encodeURIComponent(slug)}`);
}

export async function fetchPublicProjectAssets(
  slug: string,
): Promise<ProjectAssetList> {
  return apiRequest<ProjectAssetList>(
    `/api/projects/${encodeURIComponent(slug)}/assets`,
  );
}

export async function fetchCreatorProfile(
  slug: string,
): Promise<CreatorProfile> {
  return apiRequest<CreatorProfile>(
    `/api/creators/${encodeURIComponent(slug)}`,
  );
}

export async function createProject(input: {
  title: string;
  slug?: string;
  summary?: string;
  description?: string;
}): Promise<ProjectDetail> {
  return serverApi<ProjectDetail>("/api/projects", {
    method: "POST",
    body: input,
  });
}

export async function updateProject(
  slug: string,
  input: {
    title?: string;
    summary?: string | null;
    description?: string | null;
    visibility?: "private" | "unlisted" | "public";
  },
): Promise<ProjectDetail> {
  return serverApi<ProjectDetail>(
    `/api/projects/me/${encodeURIComponent(slug)}`,
    {
      method: "PATCH",
      body: input,
    },
  );
}

export async function publishProject(slug: string): Promise<ProjectDetail> {
  return serverApi<ProjectDetail>(
    `/api/projects/me/${encodeURIComponent(slug)}/publish`,
    { method: "POST" },
  );
}

export async function unpublishProject(slug: string): Promise<ProjectDetail> {
  return serverApi<ProjectDetail>(
    `/api/projects/me/${encodeURIComponent(slug)}/unpublish`,
    { method: "POST" },
  );
}

export async function deleteProject(slug: string): Promise<void> {
  await serverApi<void>(`/api/projects/me/${encodeURIComponent(slug)}`, {
    method: "DELETE",
  });
}
