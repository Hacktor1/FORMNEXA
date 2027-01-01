import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import type { OwnerModelDetail } from "../../lib/api";

// The real viewer web component needs a browser environment; these are
// server-render tests of the workspace layout, so only its module side effect
// is stubbed.
vi.mock("@google/model-viewer", () => ({}));

const { push, refresh } = vi.hoisted(() => ({
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push, refresh }),
}));

import { ModelPublishPanel } from "./model-publish-panel";
import { ModelWorkspaceEditor } from "./model-workspace-editor";

function file(
  id: number,
  filename: string,
  format: string,
  purpose: "primary" | "source" | "preview",
  isCurrent: boolean,
): OwnerModelDetail["files"][number] {
  return {
    id,
    filename,
    format,
    mime_type: null,
    size: 1024,
    purpose,
    scan_state: "clean",
    is_current: isCurrent,
    superseded_at: isCurrent ? null : "2026-12-02T10:00:00Z",
    created_at: "2026-12-01T10:00:00Z",
    download_url: `/api/models/me/model-1/files/${id}/download`,
    preview_url:
      format === "glb"
        ? `/api/models/me/model-1/files/${id}/preview`
        : null,
  };
}

function model(files: OwnerModelDetail["files"]): OwnerModelDetail {
  return {
    id: 1,
    slug: "model-1",
    title: "Desk organizer",
    description: "A useful organizer.",
    category: "Box",
    author: "Maker",
    license: {
      name: "CC BY 4.0",
      commercial_use: true,
      modification_allowed: true,
      attribution_required: true,
      source_url: null,
    },
    thumbnail: null,
    preview_file: null,
    status: "draft",
    visibility: "private",
    files,
    preview3d: {
      supported_formats: ["glb", "gltf"],
      format: "glb",
      url: "/api/models/me/model-1/files/1/preview",
    },
    created_at: "2026-12-01T10:00:00Z",
    updated_at: "2026-12-02T10:00:00Z",
  };
}

describe("Model workspace editor", () => {
  it("renders the create form when there is no model", () => {
    const html = renderToStaticMarkup(
      <ModelWorkspaceEditor locale="en" initialModel={null} />,
    );

    expect(html).toContain("New model");
    expect(html).toContain("Create model");
    expect(html).toContain("Create a model to begin.");
    expect(html).not.toContain("Model files");
    expect(html).not.toContain("Publish");
  });

  it("renders editing, files and publishing when a model exists", () => {
    const html = renderToStaticMarkup(
      <ModelWorkspaceEditor
        locale="en"
        initialModel={model([
          file(1, "part.glb", "glb", "primary", true),
          file(2, "old.stl", "stl", "primary", false),
        ])}
      />,
    );

    expect(html).toContain("Edit model");
    expect(html).toContain("Model files");
    expect(html).toContain("Uploaded files");
    expect(html).toContain("part.glb");
    expect(html).toContain("old.stl");
    expect(html).toContain("Current");
    expect(html).toContain("Superseded");
    expect(html).toContain("Publish");
  });
});

describe("ModelPublishPanel", () => {
  it.each(["pending", "scanning", "failed", "infected", undefined])("blocks a secondary file with scan state %s", (scan_state) => {
    const html = renderToStaticMarkup(
      <ModelPublishPanel locale="en" model={model([
        file(1, "main.glb", "glb", "primary", true),
        { ...file(2, "source.stl", "stl", "source", false), scan_state },
      ])} onModelChange={() => {}} />,
    );
    expect(html).toContain("All files must pass");
    expect(html).toMatch(/<button[^>]*disabled[^>]*>Publish<\/button>/);
  });

  it("disables publishing when there is no current primary file", () => {
    const html = renderToStaticMarkup(
      <ModelPublishPanel
        locale="en"
        model={model([file(1, "source.stl", "stl", "source", false)])}
        onModelChange={() => {}}
      />,
    );

    expect(html).toContain("No current primary file.");
    expect(html).toMatch(/<button[^>]*disabled[^>]*>Publish<\/button>/);
  });
});