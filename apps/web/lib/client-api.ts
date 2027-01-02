/**
 * Browser-facing API client for authenticated creator/project actions.
 *
 * All requests go through Next route handlers under `/api/...` so the internal
 * API address never reaches the browser. The session cookie and CSRF token are
 * forwarded by those route handlers.
 */
import {
  ApiError,
  type MeSession,
  type ModelFileSummary,
  type ModelListResponse,
  type OwnerModelDetail,
  type ProjectAsset,
  type ProjectAssetList,
  type CatalogResponse,
  type CreatorProfile,
  type ProjectDetail,
  type ProjectListResponse,
} from "./api";

const AUTH_SESSION = "/api/auth/session";

async function clientSession(): Promise<MeSession> {
  const response = await fetch(AUTH_SESSION, {
    credentials: "include",
    cache: "no-store",
  });
  if (!response.ok) {
    throw new ApiError(response.status, "Not authenticated");
  }
  return (await response.json()) as MeSession;
}

export async function clientApiRequest<T>(
  path: string,
  init: { binary?: boolean; method?: "GET" | "POST" | "PATCH" | "DELETE"; body?: unknown } = {},
): Promise<T> {
  const session = await clientSession();
  if (!session.authenticated || !session.csrf_token) {
    throw new ApiError(401, "Not authenticated");
  }

  const headers: Record<string, string> = {
    Accept: init.binary ? "application/zip" : "application/json",
    "X-CSRF-Token": session.csrf_token,
  };
  if (init.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(path, {
    method: init.method ?? "GET",
    credentials: "include",
    headers,
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
    cache: "no-store",
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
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

  if (init.binary) return (await response.blob()) as T;
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function clientCreateProject(input: {
  title: string;
  slug?: string;
  summary?: string;
  description?: string;
  category_id?: number | null;
  license_id?: number | null;
}): Promise<ProjectDetail> {
  return clientApiRequest<ProjectDetail>("/api/projects", {
    method: "POST",
    body: input,
  });
}

export async function clientUpdateProject(
  slug: string,
  input: {
    title?: string;
    summary?: string | null;
    description?: string | null;
    visibility?: "private" | "unlisted" | "public";
    category_id?: number | null;
    license_id?: number | null;
  },
): Promise<ProjectDetail> {
  return clientApiRequest<ProjectDetail>(
    `/api/projects/me/${encodeURIComponent(slug)}`,
    {
      method: "PATCH",
      body: input,
    },
  );
}

export async function clientPublishProject(
  slug: string,
): Promise<ProjectDetail> {
  return clientApiRequest<ProjectDetail>(
    `/api/projects/me/${encodeURIComponent(slug)}/publish`,
    { method: "POST" },
  );
}

export async function clientUnpublishProject(
  slug: string,
): Promise<ProjectDetail> {
  return clientApiRequest<ProjectDetail>(
    `/api/projects/me/${encodeURIComponent(slug)}/unpublish`,
    { method: "POST" },
  );
}

export async function clientDeleteProject(slug: string): Promise<void> {
  return clientApiRequest<void>(
    `/api/projects/me/${encodeURIComponent(slug)}`,
    {
      method: "DELETE",
    },
  );
}

export async function clientUpdateCreator(input: {
  display_name: string;
  biography?: string | null;
  profile_image_url?: string | null;
  website?: string | null;
}): Promise<unknown> {
  return clientApiRequest("/api/creators/me", {
    method: "PATCH",
    body: input,
  });
}

export async function clientCreateCreator(input: {
  display_name: string;
  slug?: string;
  biography?: string | null;
  profile_image_url?: string | null;
  website?: string | null;
}): Promise<unknown> {
  return clientApiRequest("/api/creators", {
    method: "POST",
    body: input,
  });
}

export async function clientChangePassword(input: {
  current_password: string;
  new_password: string;
}): Promise<MeSession> {
  return clientApiRequest<MeSession>("/api/auth/password/change", {
    method: "POST",
    body: input,
  });
}

export async function clientLogout(): Promise<void> {
  return clientApiRequest<void>("/api/auth/logout", { method: "POST" });
}

export async function clientFetchMyCreator(): Promise<CreatorProfile | null> {
  const response = await fetch("/api/creators/me", {
    credentials: "include",
    cache: "no-store",
  });

  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new ApiError(response.status, "Could not load creator");
  }

  return (await response.json()) as CreatorProfile;
}

export async function clientListMyProjects(): Promise<ProjectListResponse> {
  return clientApiRequest<ProjectListResponse>("/api/projects/me");
}

export async function fetchProjectCatalog(): Promise<CatalogResponse> {
  const response = await fetch("/api/projects/catalog", {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new ApiError(response.status, "Could not load catalog");
  }
  return (await response.json()) as CatalogResponse;
}

async function readApiError(response: Response): Promise<ApiError> {
  let detail = `Request failed (${response.status})`;
  try {
    const payload = (await response.json()) as { detail?: unknown };
    if (typeof payload.detail === "string") {
      detail = payload.detail;
    }
  } catch {
    // Non-JSON error body; keep the status.
  }
  return new ApiError(response.status, detail);
}

export async function clientListProjectAssets(
  slug: string,
): Promise<ProjectAssetList> {
  return clientApiRequest<ProjectAssetList>(
    `/api/projects/me/${encodeURIComponent(slug)}/assets`,
  );
}

export async function clientUploadProjectAsset(
  slug: string,
  file: File,
  input: {
    studio_project_id?: number;
    display_name?: string;
    description?: string;
    sort_order?: number;
  } = {},
): Promise<ProjectAsset> {
  const session = await clientSession();
  if (!session.authenticated || !session.csrf_token) {
    throw new ApiError(401, "Not authenticated");
  }

  const form = new FormData();
  form.append("file", file, file.name);
  if (input.studio_project_id !== undefined)
    form.append("studio_project_id", String(input.studio_project_id));
  if (input.display_name !== undefined)
    form.append("display_name", input.display_name);
  if (input.description !== undefined)
    form.append("description", input.description);
  if (input.sort_order !== undefined) {
    form.append("sort_order", String(input.sort_order));
  }

  const response = await fetch(
    `/api/projects/me/${encodeURIComponent(slug)}/assets`,
    {
      method: "POST",
      credentials: "include",
      headers: {
        Accept: "application/json",
        "X-CSRF-Token": session.csrf_token,
      },
      body: form,
      cache: "no-store",
    },
  );
  if (!response.ok) {
    throw await readApiError(response);
  }
  return (await response.json()) as ProjectAsset;
}

export async function clientUpdateProjectAsset(
  slug: string,
  assetId: number,
  input: {
    display_name?: string | null;
    description?: string | null;
    sort_order?: number;
  },
): Promise<ProjectAsset> {
  return clientApiRequest<ProjectAsset>(
    `/api/projects/me/${encodeURIComponent(slug)}/assets/${assetId}`,
    { method: "PATCH", body: input },
  );
}

export async function clientDeleteProjectAsset(
  slug: string,
  assetId: number,
): Promise<void> {
  return clientApiRequest<void>(
    `/api/projects/me/${encodeURIComponent(slug)}/assets/${assetId}`,
    { method: "DELETE" },
  );
}

export async function clientListMyModels(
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
  return clientApiRequest<ModelListResponse>(
    `/api/models/me?${params.toString()}`,
  );
}

export async function clientFetchModel(slug: string): Promise<OwnerModelDetail> {
  return clientApiRequest<OwnerModelDetail>(
    `/api/models/me/${encodeURIComponent(slug)}`,
  );
}

export async function clientCreateModel(input: {
  title: string;
  slug?: string;
  description?: string | null;
  category_id?: number | null;
  license_id?: number | null;
}): Promise<OwnerModelDetail> {
  const payload: {
    title: string;
    slug?: string;
    description?: string | null;
    category_id?: number | null;
    license_id?: number | null;
  } = { title: input.title.trim() };
  if (input.slug?.trim()) payload.slug = input.slug.trim();
  if (input.description !== undefined && input.description !== null) {
    payload.description = input.description.trim() || null;
  }
  if (input.category_id !== undefined) payload.category_id = input.category_id;
  if (input.license_id !== undefined) payload.license_id = input.license_id;
  return clientApiRequest<OwnerModelDetail>("/api/models/me", {
    method: "POST",
    body: payload,
  });
}

export async function clientUpdateModel(
  slug: string,
  input: {
    title: string;
    description?: string | null;
    category_id?: number | null;
    license_id?: number | null;
  },
): Promise<OwnerModelDetail> {
  return clientApiRequest<OwnerModelDetail>(
    `/api/models/me/${encodeURIComponent(slug)}`,
    {
      method: "PATCH",
      body: {
        title: input.title.trim(),
        description: input.description?.trim() || null,
        category_id: input.category_id ?? null,
        license_id: input.license_id ?? null,
      },
    },
  );
}

export async function clientPublishModel(
  slug: string,
  visibility: "public" | "unlisted",
): Promise<OwnerModelDetail> {
  return clientApiRequest<OwnerModelDetail>(
    `/api/models/me/${encodeURIComponent(slug)}/publish`,
    { method: "POST", body: { visibility } },
  );
}

export async function clientUnpublishModel(
  slug: string,
): Promise<OwnerModelDetail> {
  return clientApiRequest<OwnerModelDetail>(
    `/api/models/me/${encodeURIComponent(slug)}/unpublish`,
    { method: "POST" },
  );
}

export async function clientDeleteModel(slug: string): Promise<void> {
  return clientApiRequest<void>(
    `/api/models/me/${encodeURIComponent(slug)}`,
    { method: "DELETE" },
  );
}

export async function clientListModelFiles(
  slug: string,
): Promise<ModelFileSummary[]> {
  return clientApiRequest<ModelFileSummary[]>(
    `/api/models/me/${encodeURIComponent(slug)}/files`,
  );
}

export async function clientDeleteModelFile(
  slug: string,
  fileId: number,
): Promise<void> {
  return clientApiRequest<void>(
    `/api/models/me/${encodeURIComponent(slug)}/files/${fileId}`,
    { method: "DELETE" },
  );
}

function apiErrorFromText(status: number, text: string): ApiError {
  let detail = `Request failed (${status})`;
  try {
    const payload = JSON.parse(text) as { detail?: unknown };
    if (typeof payload.detail === "string") detail = payload.detail;
  } catch {
    // Non-JSON error body; keep the status.
  }
  return new ApiError(status, detail);
}

function uploadModelFileWithProgress(
  url: string,
  form: FormData,
  csrfToken: string,
  onProgress?: (percent: number) => void,
): Promise<OwnerModelDetail> {
  return new Promise((resolve, reject) => {
    if (typeof XMLHttpRequest === "undefined") {
      reject(new ApiError(0, "Upload is not available in this environment."));
      return;
    }
    const request = new XMLHttpRequest();
    request.open("POST", url);
    request.setRequestHeader("Accept", "application/json");
    request.setRequestHeader("X-CSRF-Token", csrfToken);
    request.upload.onprogress = (event) => {
      if (!event.lengthComputable || !onProgress || event.total === 0) return;
      onProgress(Math.min(100, Math.round((event.loaded / event.total) * 100)));
    };
    request.onload = () => {
      if (request.status >= 200 && request.status < 300) {
        try {
          resolve(JSON.parse(request.responseText) as OwnerModelDetail);
        } catch {
          reject(new ApiError(500, "Invalid upload response."));
        }
        return;
      }
      reject(apiErrorFromText(request.status, request.responseText));
    };
    request.onerror = () => reject(new ApiError(0, "Network error during upload."));
    request.send(form);
  });
}

export async function clientUploadModelFile(
  slug: string,
  file: File,
  purpose: "primary" | "source" | "preview",
  onProgress?: (percent: number) => void,
): Promise<OwnerModelDetail> {
  const session = await clientSession();
  if (!session.authenticated || !session.csrf_token) {
    throw new ApiError(401, "Not authenticated");
  }

  const form = new FormData();
  form.append("file", file, file.name);
  const url = `/api/models/me/${encodeURIComponent(slug)}/files?purpose=${encodeURIComponent(purpose)}`;
  return uploadModelFileWithProgress(url, form, session.csrf_token, onProgress);
}


export function clientForkProject(slug: string, number: number) {
  return clientApiRequest<ProjectDetail>(
    `/api/projects/${encodeURIComponent(slug)}/releases/${number}/fork`,
    { method: "POST" },
  );
}
