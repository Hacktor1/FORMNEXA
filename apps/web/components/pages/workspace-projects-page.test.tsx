import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type {
  ProjectListResponse,
  ProjectSummary,
} from "../../lib/api";

const { fetchMyProjects } = vi.hoisted(() => ({
  fetchMyProjects: vi.fn(),
}));

vi.mock("../../lib/server-api", () => ({
  fetchMyProjects,
}));

import { WorkspaceProjectsPage } from "./workspace-projects-page";

const creator = { slug: "maker", display_name: "Maker" };

function project(
  id: number,
  slug: string,
  title: string,
  status: ProjectSummary["status"],
  visibility: ProjectSummary["visibility"],
): ProjectSummary {
  return {
    id,
    slug,
    title,
    summary: `Summary ${slug}`,
    status,
    visibility,
    creator,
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

function list(
  projects: ProjectSummary[],
  offset = 0,
  total = projects.length,
): ProjectListResponse {
  return {
    count: projects.length,
    total,
    limit: 12,
    offset,
    query: null,
    creator: null,
    category: null,
    content_type: null,
    sort: null,
    projects,
  };
}

async function render(
  locale: "en" | "cs",
  params: {
    status?: string | string[];
    visibility?: string | string[];
    page?: string | string[];
  },
  data: ProjectListResponse,
) {
  fetchMyProjects.mockResolvedValue(data);
  return renderToStaticMarkup(
    await WorkspaceProjectsPage({
      locale,
      searchParams: Promise.resolve(params),
    }),
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Workspace projects page", () => {
  it("renders English filters, owned projects and pagination", async () => {
    const projects = Array.from({ length: 13 }, (_, index) =>
      project(index + 1, `project-${index + 1}`, `Project ${index + 1}`, "published", "public"),
    );
    const html = await render("en", {}, list(projects.slice(0, 12), 0, 13));

    expect(html).toContain("All projects");
    expect(html).toContain("Status");
    expect(html).toContain("Visibility");
    expect(html).toContain("Drafts");
    expect(html).toContain("Published");
    expect(html).toContain("Private");
    expect(html).toContain("Unlisted");
    expect(html).toContain("Public");
    expect(html).toContain("Project 1");
    expect(html).toContain("/workspace/projects/new");
    expect(html).toContain("/workspace/projects/project-1/edit");
    expect(html).toContain("/workspace/projects?page=2");
    expect(html).toContain("/workspace/projects?status=draft");
    expect(html).toContain("/workspace/projects?visibility=private");
  });

  it("persists status and visibility filters across pagination", async () => {
    const html = await render(
      "en",
      { status: "draft", visibility: "private", page: "2" },
      list([project(1, "draft-private", "Draft private", "draft", "private")], 12, 13),
    );

    expect(html).toContain("Draft private");
    expect(html).toContain("/workspace/projects?status=draft&amp;visibility=private");
    expect(html).toContain("/workspace/projects?status=draft&amp;visibility=public");
    expect(html).not.toContain("/workspace/projects?status=published\"");
  });

  it("renders Czech filters and localized create action", async () => {
    const html = await render(
      "cs",
      {},
      list([project(1, "desk-organizer", "Desk organizer", "draft", "private")]),
    );

    expect(html).toContain("Všechny projekty");
    expect(html).toContain("Stav");
    expect(html).toContain("Viditelnost");
    expect(html).toContain("Koncepty");
    expect(html).toContain("Soukromé");
    expect(html).toContain("Desk organizer");
    expect(html).toContain("/cs/workspace/projects/new");
  });

  it("shows the filtered empty state and a clear-filters action", async () => {
    const html = await render(
      "en",
      { status: "published" },
      list([], 0, 0),
    );

    expect(html).toContain("No projects match these filters");
    expect(html).toContain("Clear filters");
  });

  it("shows the first-run empty state and create action", async () => {
    const html = await render("en", {}, list([], 0, 0));

    expect(html).toContain("No projects yet");
    expect(html).toContain("Create your first project");
    expect(html).toContain("/workspace/projects/new");
  });

  it("shows an actionable error when the API request fails", async () => {
    fetchMyProjects.mockRejectedValue(new Error("boom"));
    const html = renderToStaticMarkup(
      await WorkspaceProjectsPage({
        locale: "en",
        searchParams: Promise.resolve({}),
      }),
    );

    expect(html).toContain("load your workspace");
    expect(html).toContain("Check your session");
    expect(html).toContain("/workspace/projects");
  });
});