import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ModelsResponse } from "../../lib/api";

const { fetchModels } = vi.hoisted(() => ({ fetchModels: vi.fn() }));

vi.mock("../../lib/api", () => ({ fetchModels }));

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
});