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
  author_slug: "test-author",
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

const previewDetail: ModelDetail = {
  ...detail,
  preview_file: "model.glb",
  preview3d: {
    supported_formats: ["glb", "gltf"],
    format: "glb",
    url: "/api/models/starter-robot-arm/files/1/preview",
  },
  files: [
    {
      id: 1,
      filename: "model.glb",
      format: "glb",
      size: 2048,
      created_at: null,
      download_url: "/api/models/starter-robot-arm/files/1/download",
      preview_url: "/api/models/starter-robot-arm/files/1/preview",
    },
    {
      id: 2,
      filename: "model.stl",
      format: "stl",
      size: 1024,
      created_at: null,
      download_url: "/api/models/starter-robot-arm/files/2/download",
      preview_url: null,
    },
  ],
};

const stlDetail: ModelDetail = {
  ...detail,
  preview_file: null,
  preview3d: {
    supported_formats: ["glb", "gltf"],
    format: null,
    url: null,
  },
  files: [
    {
      id: 2,
      filename: "model.stl",
      format: "stl",
      size: 1024,
      created_at: null,
      download_url: "/api/models/starter-robot-arm/files/2/download",
      preview_url: null,
    },
  ],
};

async function renderPage(
  slug = "starter-robot-arm",
  locale: "en" | "cs" = "en",
) {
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

  it("renders the GLB preview, creator link and safe file actions", async () => {
    mockedFetchModel.mockResolvedValue(previewDetail);

    const html = await renderPage();

    expect(html).toContain("Test Autor");
    expect(html).toContain("/creator/test-author");
    expect(html).toContain("/api/models/starter-robot-arm/files/1/download");
    expect(html).toContain("/api/models/starter-robot-arm/files/2/download");
    expect(html).toContain("/api/models/starter-robot-arm/files/1/preview");
    expect(html).not.toContain("Open 3D preview");
    expect(html).not.toContain("storage_key");
  });

  it("renders a fallback and download links when no 3D preview exists", async () => {
    mockedFetchModel.mockResolvedValue(stlDetail);

    const html = await renderPage();

    expect(html).not.toContain("model-viewer");
    expect(html).not.toContain("Open 3D preview");
    expect(html).toContain("/api/models/starter-robot-arm/files/2/download");
    expect(html).toContain("STL");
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
