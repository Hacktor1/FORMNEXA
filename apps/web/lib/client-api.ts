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
  type ProjectAsset,
  type ProjectAssetList,
  type CatalogResponse,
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
  init: { method?: "GET" | "POST" | "PATCH" | "DELETE"; body?: unknown } = {},
): Promise<T> {
  const session = await clientSession();
  if (!session.authenticated || !session.csrf_token) {
    throw new ApiError(401, "Not authenticated");
  }

  const headers: Record<string, string> = {
    Accept: "application/json",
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
