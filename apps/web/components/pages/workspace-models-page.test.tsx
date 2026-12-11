import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type {
  ModelListResponse,
  ModelSummary,
} from "../../lib/api";

const { fetchMyModels } = vi.hoisted(() => ({
  fetchMyModels: vi.fn(),
}));

vi.mock("../../lib/server-api", () => ({
  fetchMyModels,
}));

import { WorkspaceModelsPage } from "./workspace-models-page";

function model(
  id: number,
  slug: string,
  title: string,
  status: ModelSummary["status"],
  visibility: ModelSummary["visibility"],
): ModelSummary {
  return {
    id,
    slug,
    title,
    description: `Description ${slug}`,
    category: "Box",
    author: "Maker",
    author_slug: "maker",
    license: {
      name: "CC BY 4.0",
      commercial_use: true,
      modification_allowed: true,
      attribution_required: true,
      source_url: null,
    },
    thumbnail: null,
    preview_file: null,
    status,
    visibility,
    created_at: "2026-12-01T10:00:00Z",
    updated_at: "2026-12-02T10:00:00Z",
  };
}

function list(
  models: ModelSummary[],
  offset = 0,
  total = models.length,
): ModelListResponse {
  return {
    count: models.length,
    total,
    limit: 12,
    offset,
    query: null,
    category: null,
    models,
  };
}

async function render(
  locale: "en" | "cs",
  params: {
    status?: string | string[];
    visibility?: string | string[];
    page?: string | string[];
  },
  data: ModelListResponse,
) {
  fetchMyModels.mockResolvedValue(data);
  return renderToStaticMarkup(
    await WorkspaceModelsPage({
      locale,
      searchParams: Promise.resolve(params),
    }),
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Workspace models page", () => {
  it("renders English filters, owned models and pagination", async () => {
    const models = Array.from({ length: 13 }, (_, index) =>
      model(
        index + 1,
        `model-${index + 1}`,
        `Model ${index + 1}`,
        index % 2 === 0 ? "published" : "draft",
        index % 3 === 0 ? "private" : index % 3 === 1 ? "unlisted" : "public",
      ),
    );
    const html = await render("en", {}, list(models.slice(0, 12), 0, 13));

    expect(html).toContain("All models");
    expect(html).toContain('aria-label="Filter by status"');
    expect(html).toContain('aria-label="Filter by visibility"');
    expect(html).toContain("Draft");
    expect(html).toContain("Published");
    expect(html).toContain("Private");
    expect(html).toContain("Unlisted");
    expect(html).toContain("Public");
    expect(html).toContain("Model 1");
    expect(html).toContain("/workspace/models/model-1/edit");
    expect(html).toContain("/models/model-1");
    expect(html).toContain("/workspace/models?page=2");
    expect(html).toContain("/workspace/models?status=draft");
    expect(html).toContain("/workspace/models?visibility=private");
  });

  it("persists status and visibility filters across pagination", async () => {
    const html = await render(
      "en",
      { status: "draft", visibility: "private", page: "2" },
      list(
        [model(1, "draft-private", "Draft private", "draft", "private")],
        12,
        13,
      ),
    );

    expect(html).toContain("Draft private");
    expect(html).toContain(
      "/workspace/models?status=draft&amp;visibility=private",
    );
    expect(html).toContain("Page 2 of 2");
  });

  it("renders Czech filters and localized create action", async () => {
    const html = await render(
      "cs",
      {},
      list([model(1, "desk-organizer", "Desk organizer", "draft", "private")]),
    );

    expect(html).toContain("Všechny modely");
    expect(html).toContain('aria-label="Filtrovat podle stavu"');
    expect(html).toContain('aria-label="Filtrovat podle viditelnosti"');
    expect(html).toContain("Koncept");
    expect(html).toContain("Soukromé");
    expect(html).toContain("Desk organizer");
    expect(html).toContain("/cs/workspace/models/new");
  });

  it("shows the filtered empty state and a clear-filters action", async () => {
    const html = await render(
      "en",
      { status: "published" },
      list([], 0, 0),
    );

    expect(html).toContain("No models match these filters");
    expect(html).toContain("Clear filters");
  });

  it("shows the first-run empty state and create action", async () => {
    const html = await render("en", {}, list([], 0, 0));

    expect(html).toContain("No models yet");
    expect(html).toContain("Create your first model");
    expect(html).toContain("/workspace/models/new");
  });

  it("shows an out-of-range page instead of a first-run state", async () => {
    const html = await render(
      "en",
      { page: "3" },
      list([], 24, 13),
    );

    expect(html).toContain("Page not found");
    expect(html).toContain("This page does not exist");
    expect(html).toContain("All models");
    expect(html).toContain("Showing 0-0 of 13");
    expect(html).not.toContain("Create your first model");
  });

  it("shows an actionable error when the API request fails", async () => {
    fetchMyModels.mockRejectedValue(new Error("boom"));
    const html = renderToStaticMarkup(
      await WorkspaceModelsPage({
        locale: "en",
        searchParams: Promise.resolve({}),
      }),
    );

    expect(html).toContain("load your models");
    expect(html).toContain("Check your session and try again");
    expect(html).toContain("/workspace/models");
  });
});