import { describe, expect, it } from "vitest";
import { dictionaries, getT, type MessageKey } from "./dictionaries";

describe("translation dictionaries", () => {
  it("has identical keys in both directions", () => {
    expect(Object.keys(dictionaries.cs).sort()).toEqual(
      Object.keys(dictionaries.en).sort(),
    );
  });

  it("substitutes named params", () => {
    expect(getT("cs")("pagination.page", { page: 1, totalPages: 2 })).toBe(
      "Strana 1 z 2",
    );
    expect(getT("en")("pagination.page", { page: 3, totalPages: 12 })).toBe(
      "Page 3 of 12",
    );
  });

  it("throws for a missing key instead of falling back", () => {
    const t = getT("cs");
    expect(() => t("missing.key" as MessageKey)).toThrow(
      "Missing translation for cs.missing.key",
    );
  });

  it("does not translate user-provided model content", () => {
    const title = getT("cs")("modelCard.preview", { title: "Robot" });
    expect(title).toBe("Náhled modelu Robot");
  });

  it("uses only the corrected brand spelling in user-facing strings", () => {
    for (const locale of ["en", "cs"] as const) {
      for (const [key, value] of Object.entries(dictionaries[locale])) {
        expect(value, `${locale}.${key}`).not.toMatch(/FORNEXA/);
        expect(value, `${locale}.${key}`).not.toMatch(/Fornexa/);
      }
    }
  });

  it("describes the broader DIY ecosystem rather than only the 3D library", () => {
    expect(dictionaries.en["footer.description"]).toMatch(/DIY/i);
    expect(dictionaries.en["footer.description"]).toMatch(/project ecosystem/i);
    expect(dictionaries.en["home.lead"]).toMatch(/DIY/i);
    expect(dictionaries.en["home.lead"]).toMatch(/project ecosystem/i);
    expect(dictionaries.en["meta.homeTitle"]).toMatch(/DIY/i);

    expect(dictionaries.cs["footer.description"]).toMatch(/DIY/);
    expect(dictionaries.cs["footer.description"]).toMatch(/ekosystém/);
    expect(dictionaries.cs["home.lead"]).toMatch(/DIY/);
    expect(dictionaries.cs["home.lead"]).toMatch(/ekosystém/);
    expect(dictionaries.cs["meta.homeTitle"]).toMatch(/DIY/);
  });
});