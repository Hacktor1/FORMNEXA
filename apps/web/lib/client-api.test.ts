import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ProjectDetail } from "./api";
import {
  clientCreateProject,
  clientUpdateProject,
} from "./client-api";

const project = {
  id: 1,
  slug: "desk-organizer",
  title: "Desk organizer",
  summary: "Summary",
  description: "Description",
  status: "draft",
  visibility: "private",
  creator: { slug: "maker", display_name: "Maker" },
  category: { slug: "workshop", name: "Workshop" },
  license: {
    name: "CC BY 4.0",
    commercial_use: true,
    modification_allowed: true,
    attribution_required: true,
    source_url: null,
  },
  created_at: "2026-12-01T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
} as unknown as ProjectDetail;

describe("project API client", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/auth/session")) {
        return new Response(
          JSON.stringify({ authenticated: true, csrf_token: "csrf" }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url === "/api/projects/me/desk-organizer" && init?.method === "PATCH") {
        return new Response(JSON.stringify(project), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url === "/api/projects" && init?.method === "POST") {
        return new Response(JSON.stringify(project), {
          status: 201,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response(JSON.stringify({ detail: "Not found" }), {
        status: 404,
        headers: { "Content-Type": "application/json" },
      });
    }));
  });

  it("sends category and license ids when updating a project", async () => {
    const fetchMock = vi.mocked(fetch);
    const result = await clientUpdateProject("desk-organizer", {
      category_id: 3,
      license_id: 7,
    });

    expect(result.slug).toBe("desk-organizer");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/projects/me/desk-organizer",
      expect.objectContaining({ method: "PATCH" }),
    );
    const body = JSON.parse(
      String((fetchMock.mock.calls.find(([, init]) => init?.method === "PATCH")?.[1]?.body)),
    );
    expect(body).toEqual({ category_id: 3, license_id: 7 });
  });

  it("sends category and license ids when creating a project", async () => {
    const fetchMock = vi.mocked(fetch);
    await clientCreateProject({
      title: "Desk organizer",
      category_id: 3,
      license_id: 7,
    });

    const body = JSON.parse(
      String((fetchMock.mock.calls.find(([, init]) => init?.method === "POST")?.[1]?.body)),
    );
    expect(body).toEqual({
      title: "Desk organizer",
      category_id: 3,
      license_id: 7,
    });
  });
});