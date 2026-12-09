import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import type { ProjectAsset } from "../../lib/api";
import { ProjectAssetManager } from "./project-asset-manager";

const { refresh } = vi.hoisted(() => ({ refresh: vi.fn() }));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh, push: vi.fn() }),
}));

const asset: ProjectAsset = {
  id: 1,
  filename: "bracket.stl",
  display_name: "Bracket",
  description: "Test bracket",
  asset_type: "3d_model",
  format: "stl",
  mime_type: "model/stl",
  size_bytes: 2048,
  sha256: "0123456789abcdef0123456789abcdef",
  sort_order: 0,
  created_at: "2026-12-08T12:00:00Z",
  download_url: "/api/assets/1/download",
  preview_url: null,
  project_slug: "bracket",
};

describe("ProjectAssetManager", () => {
  it("renders the manager and the uploaded asset without exposing storage paths", () => {
    const html = renderToStaticMarkup(
      <ProjectAssetManager
        locale="en"
        slug="bracket"
        initialAssets={[asset]}
      />,
    );

    expect(html).toContain("Project assets");
    expect(html).toContain("Bracket");
    expect(html).toContain("bracket.stl");
    expect(html).toContain("Download");
    expect(html).toContain("Edit");
    expect(html).toContain("Delete");
    expect(html).toContain("SHA-256 0123456789abcdef…");
    expect(html).not.toContain("/storage/");
    expect(html).not.toContain("storage_key");
  });

  it("renders Czech labels and the empty state", () => {
    const csHtml = renderToStaticMarkup(
      <ProjectAssetManager locale="cs" slug="bracket" initialAssets={[]} />,
    );

    expect(csHtml).toContain("Projektní soubory");
    expect(csHtml).toContain("Zatím žádné soubory");
  });
});
