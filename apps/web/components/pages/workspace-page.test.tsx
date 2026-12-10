import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  ApiError,
  type CreatorProfile,
  type ProjectSummary,
  type WorkspaceResponse,
} from "../../lib/api";

const { fetchMyCreator, fetchWorkspace } = vi.hoisted(() => ({
  fetchMyCreator: vi.fn(),
  fetchWorkspace: vi.fn(),
}));

vi.mock("../../lib/server-api", () => ({
  fetchMyCreator,
  fetchWorkspace,
}));

import { WorkspacePage } from "./workspace-page";

const creator: CreatorProfile = {
  slug: "maker",
  display_name: "Maker",
  biography: null,
  profile_image_url: null,
  website: null,
  created_at: null,
  updated_at: null,
};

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

const workspace: WorkspaceResponse = {
  counts: {
    total: 5,
    drafts: 2,
    published: 3,
    private: 1,
    unlisted: 1,
    public: 3,
  },
  recent: [
    project(1, "desk-organizer", "Desk organizer", "draft", "private"),
    project(2, "robot-arm", "Robot arm", "published", "public"),
  ],
};

async function render(
  locale: "en" | "cs",
  options: {
    creator?: CreatorProfile | null;
    workspaceData?: WorkspaceResponse;
    creatorError?: unknown;
    workspaceError?: unknown;
  } = {},
) {
  fetchMyCreator.mockImplementation(() => {
    if (options.creatorError) return Promise.reject(options.creatorError);
    return Promise.resolve(options.creator === undefined ? creator : options.creator);
  });
  fetchWorkspace.mockImplementation(() => {
    if (options.workspaceError) return Promise.reject(options.workspaceError);
    return Promise.resolve(options.workspaceData ?? workspace);
  });
  return renderToStaticMarkup(
    await WorkspacePage({ locale }),
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Workspace page", () => {
  it("renders English counts and owned project links", async () => {
    const html = await render("en");

    expect(html).toContain("Workspace");
    expect(html).toContain("Maker");
    expect(html).toContain("All projects");
    expect(html).toContain("Drafts");
    expect(html).toContain("Published");
    expect(html).toContain("Private");
    expect(html).toContain("Unlisted");
    expect(html).toContain("Public");
    expect(html).toContain("Desk organizer");
    expect(html).toContain("/workspace/projects/desk-organizer/edit");
    expect(html).toContain("/workspace/projects/robot-arm/edit");
  });

  it("renders Czech counts and links", async () => {
    const html = await render("cs");

    expect(html).toContain("Pracovní prostor");
    expect(html).toContain("Všechny projekty");
    expect(html).toContain("Koncepty");
    expect(html).toContain("Zveřejněné");
    expect(html).toContain("Soukromé");
    expect(html).toContain("Není ve výčtu");
    expect(html).toContain("Veřejné");
    expect(html).toContain("Desk organizer");
    expect(html).toContain("/cs/workspace/projects/desk-organizer/edit");
  });

  it("shows creator setup instead of project creation without a profile (EN)", async () => {
    const html = await render("en", { creator: null });

    expect(html).toContain("Create your creator profile");
    expect(html).toContain("/creator/edit");
    expect(html).not.toContain("New project");
    expect(html).not.toContain("/workspace/projects/new");
  });

  it("shows creator setup instead of project creation without a profile (CS)", async () => {
    const html = await render("cs", { creator: null });

    expect(html).toContain("Vytvořte svůj profil tvůrce");
    expect(html).toContain("/cs/creator/edit");
    expect(html).not.toContain("Nový projekt");
    expect(html).not.toContain("/cs/workspace/projects/new");
  });

  it("shows an error state when the workspace API fails", async () => {
    const html = await render("en", {
      workspaceError: new ApiError(500, "internal boom"),
    });

    expect(html).toContain("Couldn");
    expect(html).toContain("load your workspace");
    expect(html).toContain("Check your session and try again");
    expect(html).not.toContain("internal boom");
    expect(html).not.toContain("Maker");
  });

  it("shows a login state when the session is invalid", async () => {
    const html = await render("en", {
      creatorError: new ApiError(401, "unauthenticated"),
    });

    expect(html).toContain("Please sign in to open your workspace");
    expect(html).toContain("/login");
    expect(html).not.toContain("Maker");
  });

  it("shows the empty state when there are no recent projects", async () => {
    fetchMyCreator.mockResolvedValue(creator);
    fetchWorkspace.mockResolvedValue({ counts: workspace.counts, recent: [] });

    const html = await renderToStaticMarkup(await WorkspacePage({ locale: "en" }));

    expect(html).toContain("No projects yet");
    expect(html).toContain("New project");
  });
});