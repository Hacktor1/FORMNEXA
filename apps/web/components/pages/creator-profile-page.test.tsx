import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type {
  CreatorProfile,
  ProjectListResponse,
  ProjectSummary,
} from "../../lib/api";

const {
  fetchCreatorProfile,
  fetchCreatorProjectList,
  fetchMyCreator,
  getServerSession,
} = vi.hoisted(() => ({
  fetchCreatorProfile: vi.fn(),
  fetchCreatorProjectList: vi.fn(),
  fetchMyCreator: vi.fn(),
  getServerSession: vi.fn(),
}));

vi.mock("../../lib/server-api", () => ({
  fetchCreatorProfile,
  fetchCreatorProjectList,
  fetchMyCreator,
  getServerSession,
}));

import { CreatorProfilePage } from "./creator-profile-page";

const creator: CreatorProfile = {
  slug: "maker",
  display_name: "Maker",
  biography: "I build small robots.",
  profile_image_url: null,
  website: null,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-02-01T00:00:00Z",
};

function project(id: number, title: string): ProjectSummary {
  return {
    id,
    slug: `project-${id}`,
    title,
    summary: `Summary ${id}`,
    status: "published",
    visibility: "public",
    creator: { slug: "maker", display_name: "Maker" },
    category: { slug: "robotics", name: "Robotics" },
    license: {
      name: "CC BY 4.0",
      commercial_use: true,
      modification_allowed: true,
      attribution_required: true,
      source_url: null,
    },
    created_at: "2026-02-01T00:00:00Z",
    updated_at: "2026-02-02T00:00:00Z",
  };
}

function list(projects: ProjectSummary[]): ProjectListResponse {
  return {
    count: projects.length,
    total: projects.length,
    limit: 12,
    offset: 0,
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
  options: { owner?: boolean; projects?: ProjectSummary[] } = {},
) {
  fetchCreatorProfile.mockResolvedValue(creator);
  fetchCreatorProjectList.mockResolvedValue(
    list(options.projects ?? [project(1, "Robot arm")]),
  );
  fetchMyCreator.mockResolvedValue(
    options.owner ? creator : { slug: "someone-else", display_name: "Other" },
  );
  getServerSession.mockResolvedValue(
    options.owner
      ? {
          authenticated: true,
          user: { id: 1, email: "maker@example.com", display_name: "Maker" },
          csrf_token: "csrf",
        }
      : { authenticated: false },
  );

  return renderToStaticMarkup(
    await CreatorProfilePage({ locale, slug: "maker" }),
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Creator profile page", () => {
  it("renders English portfolio and public links", async () => {
    const html = await render("en");

    expect(html).toContain("Maker");
    expect(html).toContain("I build small robots.");
    expect(html).toContain("Published projects");
    expect(html).toContain("Robot arm");
    expect(html).toContain("/projects/project-1");
    expect(html).not.toContain("/creator/edit");
  });

  it("renders Czech portfolio labels", async () => {
    const html = await render("cs");

    expect(html).toContain("Zveřejněné projekty");
    expect(html).toContain("Robot arm");
  });

  it("shows owner actions and the owner note", async () => {
    const html = await render("en", { owner: true });

    expect(html).toContain("Edit profile");
    expect(html).toContain("You own this profile.");
  });

  it("shows the empty portfolio state", async () => {
    const html = await render("en", { projects: [] });

    expect(html).toContain("No published projects yet");
    expect(html).toContain(
      "This creator has not published any projects yet.",
    );
  });
});