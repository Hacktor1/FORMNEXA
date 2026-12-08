import { describe, expect, it } from "vitest";
import {
  localizedPath,
  localeFromPath,
  switchLocalePath,
} from "./routing";

describe("locale routing", () => {
  it("treats the default locale as unprefixed", () => {
    expect(localeFromPath("/")).toEqual({ locale: "en", path: "/" });
    expect(localeFromPath("/explore")).toEqual({
      locale: "en",
      path: "/explore",
    });
    expect(localeFromPath("/models/example")).toEqual({
      locale: "en",
      path: "/models/example",
    });
  });

  it("treats /cs and nested /cs paths as Czech", () => {
    expect(localeFromPath("/cs")).toEqual({ locale: "cs", path: "/" });
    expect(localeFromPath("/cs/explore")).toEqual({
      locale: "cs",
      path: "/explore",
    });
    expect(localeFromPath("/cs/models/example")).toEqual({
      locale: "cs",
      path: "/models/example",
    });
  });

  it("falls back to English for unknown locales", () => {
    expect(localeFromPath("/de")).toEqual({ locale: "en", path: "/de" });
    expect(localeFromPath("/cs-DE/explore")).toEqual({
      locale: "en",
      path: "/cs-DE/explore",
    });
  });

  it("builds localized paths and preserves locale prefixes", () => {
    expect(localizedPath("/explore", "en")).toBe("/explore");
    expect(localizedPath("/explore", "cs")).toBe("/cs/explore");
    expect(localizedPath("/cs/explore", "cs")).toBe("/cs/explore");
    expect(localizedPath("/", "cs")).toBe("/cs");
  });

  it("switches locale while preserving query parameters", () => {
    const search = "q=robot&category=robotics&page=2";
    expect(switchLocalePath("/explore", "cs", search)).toBe(
      `/cs/explore?${search}`,
    );
    expect(switchLocalePath("/cs/explore", "en", search)).toBe(
      `/explore?${search}`,
    );
  });
});