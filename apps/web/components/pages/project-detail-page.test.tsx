import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, type ProjectAsset, type ProjectDetail } from "../../lib/api";

const {
  fetchPublicProject,
  fetchPublicProjectAssets,
  fetchOwnedProject,
  fetchOwnedProjectAssets,
  getServerSession,
} = vi.hoisted(() => ({
  fetchPublicProject: vi.fn(),
  fetchPublicProjectAssets: vi.fn(),
  fetchOwnedProject: vi.fn(),
  fetchOwnedProjectAssets: vi.fn(),
  getServerSession: vi.fn(),
}));

vi.mock("../../lib/server-api", () => ({
  fetchPublicProject,
  fetchPublicProjectAssets,
  fetchOwnedProject,
  fetchOwnedProjectAssets,
  getServerSession,
}));

vi.mock("../projects/project-actions", () => ({
  ProjectActions: ({ status }: { status: string }) => (
    <div data-testid="project-actions">{status}</div>
  ),
}));

import { ProjectDetailPage } from "./project-detail-page";

const license = {
  name: "CC BY 4.0",
  commercial_use: true,
  modification_allowed: true,
  attribution_required: true,
  source_url: "https://creativecommons.org/licenses/by/4.0/",
};

const draftProject: ProjectDetail = {
  id: 1,
  slug: "desk-organizer",
  title: "Desk organizer",
  summary: "A small wooden organizer",
  description: "Cut, drill and assemble the parts.",
  status: "draft",
  visibility: "private",
  creator: { slug: "maker", display_name: "Maker" },
  category: { slug: "workshop", name: "Workshop" },
  license,
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-02T10:00:00Z",
};

const modelAsset: ProjectAsset = {
  id: 1,
  filename: "model.stl",
  display_name: "Main model",
  description: null,
  asset_type: "3d_model",
  format: "stl",
  mime_type: "model/stl",
  size_bytes: 1024,
  sha256: "0".repeat(64),
  sort_order: 0,
  created_at: "2026-12-02T10:00:00Z",
  download_url: "/api/projects/desk-organizer/assets/1/download",
  preview_url: null,
  project_slug: "desk-organizer",
};

const imageAsset: ProjectAsset = {
  id: 2,
  filename: "preview.png",
  display_name: "Preview",
  description: null,
  asset_type: "image",
  format: "png",
  mime_type: "image/png",
  size_bytes: 2048,
  sha256: "1".repeat(64),
  sort_order: 1,
  created_at: "2026-12-02T11:00:00Z",
  download_url: "/api/projects/desk-organizer/assets/2/download",
  preview_url: "/api/projects/desk-organizer/assets/2/preview",
  project_slug: "desk-organizer",
};

async function render(
  locale: "en" | "cs",
  options: {
    publicProject?: ProjectDetail | Error;
    ownedProject?: ProjectDetail | Error;
    session?: unknown;
    assets?: ProjectAsset[];
    ownedAssets?: ProjectAsset[];
  } = {},
) {
  fetchPublicProject.mockReset();
  fetchPublicProjectAssets.mockReset();
  fetchOwnedProject.mockReset();
  fetchOwnedProjectAssets.mockReset();
  getServerSession.mockReset();

  fetchPublicProject.mockImplementation(async () => {
    if (options.publicProject instanceof Error) throw options.publicProject;
    return options.publicProject ?? draftProject;
  });
  fetchOwnedProject.mockImplementation(async () => {
    if (options.ownedProject instanceof Error) throw options.ownedProject;
    return options.ownedProject ?? draftProject;
  });
  getServerSession.mockResolvedValue(
    options.session ?? {
      authenticated: false,
      user: undefined,
      csrf_token: undefined,
    },
  );
  fetchPublicProjectAssets.mockResolvedValue({
    assets: options.assets ?? [modelAsset, imageAsset],
  });
  fetchOwnedProjectAssets.mockResolvedValue({
    assets: options.ownedAssets ?? options.assets ?? [modelAsset, imageAsset],
  });

  return renderToStaticMarkup(
    await ProjectDetailPage({ locale, slug: "desk-organizer" }),
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Project detail page", () => {
  it("renders English metadata and the file manifest", async () => {
    const html = await render("en");

    expect(html).toContain("Desk organizer");
    expect(html).toContain("Workshop");
    expect(html).toContain("CC BY 4.0");
    expect(html).toContain("Commercial use");
    expect(html).toContain("Project assets");
    expect(html).toContain("File manifest");
    expect(html).toContain("Main model");
    expect(html).toContain("model.stl");
    expect(html).toContain("Preview");
    expect(html).toContain("Download only");
  });

  it("renders Czech metadata and file manifest", async () => {
    const html = await render("cs");

    expect(html).toContain("Desk organizer");
    expect(html).toContain("Pracovna");
    expect(html).toContain("CC BY 4.0");
    expect(html).toContain("Komerční využití");
    expect(html).toContain("Projektní soubory");
    expect(html).toContain("Seznam souborů");
    expect(html).toContain("Jen ke stažení");
  });

  it("lets the owner open a private draft and shows draft controls", async () => {
    const html = await render("en", {
      publicProject: new ApiError(404, "Project not found"),
      ownedProject: draftProject,
      session: {
        authenticated: true,
        user: { id: 1, email: "maker@example.com", display_name: "Maker" },
        csrf_token: "csrf",
      },
    });

    expect(html).toContain("Draft");
    expect(html).toContain("Private");
    expect(html).toContain("data-testid=\"project-actions\"");
    expect(html).toContain("draft");
  });

  it("shows the owner asset manifest when opening a private draft", async () => {
    const ownedAsset = {
      ...modelAsset,
      id: 99,
      display_name: "Owner asset",
    };
    const html = await render("en", {
      publicProject: new ApiError(404, "Project not found"),
      ownedProject: draftProject,
      session: {
        authenticated: true,
        user: { id: 1, email: "maker@example.com", display_name: "Maker" },
        csrf_token: "csrf",
      },
      ownedAssets: [ownedAsset],
    });

    expect(html).toContain("Owner asset");
    expect(html).not.toContain("Main model");
  });

  it("shows the no-license and empty-asset states", async () => {
    const html = await render("en", {
      publicProject: {
        ...draftProject,
        status: "published",
        visibility: "public",
        license: null,
      },
      assets: [],
    });

    expect(html).toContain("No license assigned");
    expect(html).toContain("This project has no assets yet.");
  });
});