import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import { ModelThumbnail } from "./model-thumbnail";

const props = { alt: "Model preview", priority: false, sizes: "100vw" };

describe("model thumbnail sources", () => {
  it.each([null, "", "https://unexpected.example/x.jpg", "//unexpected.example/x.jpg"])(
    "renders a neutral placeholder for %s",
    (src) => {
      const html = renderToStaticMarkup(<ModelThumbnail {...props} src={src} />);
      expect(html).toContain("model-thumbnail-placeholder");
      expect(html).not.toContain("<img");
    },
  );

  it("avoids CDN requests while retaining local previews in offline builds", () => {
    vi.stubEnv("NEXT_PUBLIC_FORMNEXA_OFFLINE_THUMBNAILS", "1");
    try {
      const remote = renderToStaticMarkup(
        <ModelThumbnail {...props} src="https://cdn.formnexa.dev/thumbs/model.jpg" />,
      );
      expect(remote).toContain("model-thumbnail-placeholder");
      expect(remote).not.toContain("<img");
      const local = renderToStaticMarkup(
        <ModelThumbnail {...props} src="/api/models/local/files/1/preview" />,
      );
      expect(local).toContain('src="/api/models/local/files/1/preview"');
    } finally {
      vi.unstubAllEnvs();
    }
  });

  it("preserves optimization for the configured CDN", () => {
    const html = renderToStaticMarkup(
      <ModelThumbnail {...props} src="https://cdn.formnexa.dev/thumbs/model.jpg" />,
    );
    expect(html).toContain("/_next/image?");
    expect(html).toContain('alt="Model preview"');
  });

  it("preserves direct delivery for same-origin assets", () => {
    const html = renderToStaticMarkup(
      <ModelThumbnail {...props} src="/api/models/example/files/1/preview" />,
    );
    expect(html).toContain('src="/api/models/example/files/1/preview"');
    expect(html).not.toContain("/_next/image?");
  });
});
