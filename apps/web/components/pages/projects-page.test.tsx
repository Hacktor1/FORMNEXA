import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ProjectListResponse, ProjectSummary } from "../../lib/api";

const { fetchPublicProjects } = vi.hoisted(() => ({
  fetchPublicProjects: vi.fn(),
}));

vi.mock("../../lib/server-api", () => ({
  fetchPublicProjects,
}));

import { ProjectsPage } from "./projects-page";

function project(id: number, title: string): ProjectSummary {
  return {
    id,
    slug: `project-${id}`,
    title,
    summary: `Summary ${id}`,
    status: "published",
    visibility: "public",
    creator: { slug: "maker", display_name: "Maker" },
    category: { slug: "workshop", name: "Workshop" },
    license: {
      name: "CC BY 4.0",
      commercial_use: true,
      modification_allowed: true,
      attribution_required: true,
      source_url: null,
    },
    created_at: "2026-12-01T10:00:00Z",
    updated_at: "2026-12-02T10:00:00Z",
  };
}

function list(projects: ProjectSummary[]): ProjectListResponse {
  return {
    count: projects.length,
    total: 25,
    limit: 12,
    offset: 12,
    query: "robot",
    creator: null,
    category: null,
    content_type: null,
    sort: "created",
    projects,
  };
}

async function render(
  locale: "en" | "cs",
  searchParams: Record<string, string> = { q: "robot", offset: "12" },
) {
  fetchPublicProjects.mockResolvedValue(
    list([project(1, "Robot arm"), project(2, "Desk organizer")]),
  );
  return renderToStaticMarkup(
    await ProjectsPage({ locale, searchParams }),
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Projects page", () => {
  it("passes filters and offset as an object to the API", async () => {
    const html = await render("en", { q: "robot", offset: "12" });

    expect(fetchPublicProjects).toHaveBeenCalledWith({
      query: "robot",
      limit: 12,
      offset: 12,
    });
    expect(html).toContain("Projects");
    expect(html).toContain("Robot arm");
    expect(html).toContain("Desk organizer");
  });

  it("renders Czech labels", async () => {
    const html = await render("cs");

    expect(html).toContain("Projekty");
    expect(html).toContain("Robot arm");
  });

  it("passes a content type filter and resets pagination when it changes", async () => {
    const html = await render("en", {
      q: "robot",
      content_type: "3d_model",
    });

    expect(fetchPublicProjects).toHaveBeenCalledWith({
      query: "robot",
      limit: 12,
      offset: 0,
      contentType: "3d_model",
    });
    expect(html).toContain("3D models");
    expect(html).toContain("/projects?q=robot&amp;content_type=3d_model");
  });
});