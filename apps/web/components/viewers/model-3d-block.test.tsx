import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Model3DBlock } from "./model-3d-block";

describe("Model3DBlock", () => {
  it("does not render a 3D viewer when preview3d.url is unavailable", () => {
    const enHtml = renderToStaticMarkup(
      <Model3DBlock url={null} format={null} alt="3D preview" />,
    );
    expect(enHtml).not.toContain("model-viewer");
    expect(enHtml).toContain("3D preview will be available");

    const csHtml = renderToStaticMarkup(
      <Model3DBlock url={null} format={null} alt="3D náhled" locale="cs" />,
    );
    expect(csHtml).toContain("3D náhled bude dostupný");
  });
});