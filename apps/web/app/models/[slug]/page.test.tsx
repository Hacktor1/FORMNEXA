import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, type ModelDetail } from "../../../lib/api";
import { ModelDetailPage } from "../../../components/pages/model-detail-page";

vi.mock("next/navigation", () => ({
  notFound: () => {
    throw new Error("NEXT_NOT_FOUND");
  },
}));

vi.mock("../../../lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../../lib/api")>();
  return { ...actual, fetchModel: vi.fn() };
});

import { fetchModel } from "../../../lib/api";

const mockedFetchModel = vi.mocked(fetchModel);

const detail: ModelDetail = {
  id: 1,
  slug: "starter-robot-arm",
  title: "Testovací robot",
  description: "Testovací popis",
  category: "robotics",
  author: "Test Autor",
  license: {
    name: "Test licence",
    commercial_use: true,
    modification_allowed: true,
    attribution_required: false,
    source_url: null,
  },
  thumbnail: null,
  preview_file: null,
  files: [],
  preview3d: { supported_formats: ["glb", "gltf"], format: null, url: null },
  created_at: null,
  updated_at: null,
  visibility: "public",
  status: "published",
};

async function renderPage(slug = "starter-robot-arm", locale: "en" | "cs" = "en") {
  const element = await ModelDetailPage({
    locale,
    params: Promise.resolve({ slug }),
  });
  return renderToStaticMarkup(element);
}

beforeEach(() => {
  mockedFetchModel.mockReset();
});

describe("Model detail page", () => {
  it("renders the detail for a successful fetch", async () => {
    mockedFetchModel.mockResolvedValue(detail);

    const html = await renderPage();

    expect(html).toContain("Testovací robot");
    expect(html).not.toContain("Couldn't load model");
    expect(html).not.toContain("model-viewer");
  });

  it("renders Czech labels when the locale is cs", async () => {
    mockedFetchModel.mockResolvedValue(detail);

    const html = await renderPage("starter-robot-arm", "cs");

    expect(html).toContain("Vytvořeno");
    expect(html).not.toContain("Created");
  });

  it("renders ErrorState for an API error instead of a false 404", async () => {
    mockedFetchModel.mockRejectedValue(new ApiError(500, "API server error"));

    const html = await renderPage();

    expect(html).toContain("load model");
    expect(html).not.toContain("Neexistuje");
  });

  it("renders ErrorState on a network error", async () => {
    mockedFetchModel.mockRejectedValue(new Error("fetch failed"));

    const html = await renderPage();

    expect(html).toContain("load model");
    expect(html).not.toContain("Neexistuje");
  });

  it("renders ErrorState when a non-ApiError carries a 404-like message", async () => {
    mockedFetchModel.mockRejectedValue(new Error("404"));

    const html = await renderPage();

    expect(html).toContain("load model");
  });

  it("calls notFound for a real API 404", async () => {
    mockedFetchModel.mockRejectedValue(new ApiError(404, "not found"));

    await expect(renderPage("missing-model")).rejects.toThrow("NEXT_NOT_FOUND");
  });
});
