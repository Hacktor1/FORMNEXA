import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import type { ProjectAsset } from "../../lib/api";
import { ProjectAssetGrid } from "./project-asset-grid";

function asset(id: number, overrides: Partial<ProjectAsset> = {}): ProjectAsset {
  return {
    id,
    filename: `file-${id}.bin`,
    display_name: `File ${id}`,
    description: null,
    asset_type: "3d_model",
    format: "stl",
    mime_type: "model/stl",
    size_bytes: 1024,
    sha256: "0".repeat(64),
    sort_order: id,
    created_at: "2026-12-02T10:00:00Z",
    download_url: `/download/${id}`,
    preview_url: null,
    project_slug: "project",
    ...overrides,
  };
}

describe("ProjectAssetGrid", () => {
  it("marks non-preview assets as download only and shows image previews", () => {
    const html = renderToStaticMarkup(
      ProjectAssetGrid({
        locale: "en",
        assets: [
          asset(1),
          asset(2, {
            asset_type: "image",
            format: "png",
            mime_type: "image/png",
            preview_url: "/preview/2",
          }),
        ],
      }),
    );

    expect(html).toContain("Download only");
    expect(html).toContain("preview/2");
    expect(html).toContain("File 1");
  });
});