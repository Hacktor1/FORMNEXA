import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type {
  ModelsResponse,
  ProjectListResponse,
  ProjectSummary,
} from "../../lib/api";

const { fetchModels, fetchPublicProjects } = vi.hoisted(() => ({
  fetchModels: vi.fn(),
  fetchPublicProjects: vi.fn(),
}));

vi.mock("../../lib/api", () => ({ fetchModels }));
vi.mock("../../lib/server-api", () => ({ fetchPublicProjects }));

import { ExplorePage } from "./explore-page";
import type { ModelCardData } from "../../lib/api";

function model(id: number): ModelCardData {
  return {
    id,
    slug: `model-${id}`,
    title: `Model ${id}`,
    description: `Description ${id}`,
    category: "robotics",
    author: "Test Author",
    license: {
      name: "CC BY 4.0",
      commercial_use: true,
      modification_allowed: true,
      attribution_required: true,
      source_url: null,
    },
    thumbnail: null,
    preview_file: null,
  };
}

const data: ModelsResponse = {
  count: 13,
  total: 13,
  limit: 12,
  offset: 0,
  query: null,
  category: null,
  models: Array.from({ length: 13 }, (_, index) => model(index + 1)),
};

const project: ProjectSummary = {
  id: 1,
  slug: "project-1",
  title: "Project 1",
  summary: "A real project",
  status: "published",
  visibility: "public",
  creator: { slug: "maker", display_name: "Maker" },
  category: { slug: "robotics", name: "Robotics" },
  license: null,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

const projectData: ProjectListResponse = {
  count: 1,
  total: 1,
  limit: 12,
  offset: 0,
  query: "robot",
  creator: null,
  category: null,
  content_type: "3d_model",
  sort: "created",
  projects: [project],
};

const emptyProjectData: ProjectListResponse = {
  ...projectData,
  count: 0,
  total: 0,
  projects: [],
};

async function renderExplore(
  locale: "en" | "cs",
  searchParams: Record<string, string> = { q: "robot", category: "robotics" },
) {
  return renderToStaticMarkup(
    await ExplorePage({
      locale,
      searchParams: Promise.resolve(searchParams),
    }),
  );
}

beforeEach(() => {
  fetchModels.mockReset();
  fetchModels.mockResolvedValue(data);
  fetchPublicProjects.mockReset();
  fetchPublicProjects.mockResolvedValue(projectData);
});

describe("Explore page", () => {
  it("renders English labels and pagination links", async () => {
    const html = await renderExplore("en");
    const normalized = html.replace(/&amp;/g, "&");

    expect(html).toContain("Showing");
    expect(html).toContain("1–12 of 13");
    expect(html).toContain("Search and browse models");
    expect(normalized).toContain(
      "/explore?q=robot&category=robotics&page=2",
    );
    expect(fetchModels).toHaveBeenCalledWith("robot", "robotics", 12, 0);
  });

  it("renders Czech labels and paginates under /cs", async () => {
    const html = await renderExplore("cs");
    const normalized = html.replace(/&amp;/g, "&");

    expect(html).toContain("Zobrazeno");
    expect(html).toContain("1–12 z 13");
    expect(html).toContain("Hledejte a procházejte modely");
    expect(normalized).toContain(
      "/cs/explore?q=robot&category=robotics&page=2",
    );
    expect(fetchModels).toHaveBeenCalledWith("robot", "robotics", 12, 0);
  });

  it("renders projects from the public API with view and filters preserved", async () => {
    fetchPublicProjects.mockResolvedValue(projectData);
    const html = await renderExplore("en", {
      q: "robot",
      view: "projects",
      content_type: "3d_model",
    });
    const normalized = html.replace(/&amp;/g, "&");

    expect(fetchPublicProjects).toHaveBeenCalledWith({
      query: "robot",
      contentType: "3d_model",
      sort: "created",
      limit: 12,
      offset: 0,
    });
    expect(fetchModels).not.toHaveBeenCalled();
    expect(html).toContain("Discover public projects");
    expect(html).toContain("Project 1");
    expect(html).toContain("Models");
    expect(normalized).toContain(
      "/explore?q=robot&view=projects&content_type=3d_model",
    );
  });

  it("renders the Czech project view and uses the Czech API labels", async () => {
    fetchPublicProjects.mockResolvedValue(projectData);
    const html = await renderExplore("cs", {
      view: "projects",
      q: "robot",
    });
    const normalized = html.replace(/&amp;/g, "&");

    expect(fetchPublicProjects).toHaveBeenCalledWith({
      query: "robot",
      contentType: undefined,
      sort: "created",
      limit: 12,
      offset: 0,
    });
    expect(html).toContain("Objevte veřejné projekty");
    expect(html).toContain("Project 1");
    expect(normalized).toContain("/cs/explore?q=robot&view=projects");
  });

  it("shows a useful project empty state", async () => {
    fetchPublicProjects.mockResolvedValue(emptyProjectData);
    const html = await renderExplore("en", { view: "projects" });

    expect(html).toContain("No public projects yet");
    expect(html).toContain("Published projects will appear here.");
    expect(html).toContain("/explore?view=projects");
  });

  it("shows an actionable project error state", async () => {
    fetchPublicProjects.mockRejectedValue(new Error("boom"));
    const html = await renderExplore("en", { view: "projects", q: "robot" });

    expect(html).toContain("Projects unavailable");
    expect(html).toContain("Check API availability and try again.");
    expect(html).toContain("/explore?q=robot&amp;view=projects");
  });
});