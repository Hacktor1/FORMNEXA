import { describe, expect, it } from "vitest";
import { pageMetadata } from "./metadata";

describe("localized page metadata", () => {
  it("uses localized title and description", () => {
    const metadata = pageMetadata(
      "cs",
      "/explore",
      "meta.exploreTitle",
      "meta.exploreDescription",
    );

    expect(metadata.title).toBe("Hledejte a procházejte 3D modely");
    expect(metadata.description).toMatch(/Prohledávejte/);
  });

  it("builds canonical and alternates for both locales", () => {
    const metadata = pageMetadata(
      "cs",
      "/models/example",
      "meta.modelTitle",
      "meta.modelDescription",
    );

    expect(metadata.alternates?.canonical).toMatch(/\/cs\/models\/example$/);
    expect(metadata.alternates?.languages?.en).toMatch(/\/models\/example$/);
    expect(metadata.alternates?.languages?.cs).toMatch(/\/cs\/models\/example$/);
  });

  it("supports model title overrides without changing canonical paths", () => {
    const metadata = pageMetadata(
      "cs",
      "/models/example",
      "meta.modelTitle",
      "meta.modelDescription",
      { title: "Testovací robot", description: "Testovací popis" },
    );

    expect(metadata.title).toBe("Testovací robot");
    expect(metadata.description).toBe("Testovací popis");
    expect(metadata.alternates?.canonical).toMatch(/\/cs\/models\/example$/);
  });
});