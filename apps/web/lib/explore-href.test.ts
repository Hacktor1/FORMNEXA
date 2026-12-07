import { describe, expect, it } from "vitest";
import { buildExploreHref } from "./explore-href";
import { modelCountLabel, modelRangeLabel } from "./count";

describe("buildExploreHref", () => {
  it("preserves query and category and drops page 1", () => {
    expect(
      buildExploreHref({
        q: " robot arm ",
        category: "robotics",
        page: 1,
      }),
    ).toBe("/explore?q=robot+arm&category=robotics");
  });

  it("encodes unicode and preserves page 2", () => {
    expect(
      buildExploreHref({
        q: "šroub",
        category: "nástroje",
        page: 2,
      }),
    ).toBe("/explore?q=%C5%A1roub&category=n%C3%A1stroje&page=2");
  });

  it("returns the bare explore route without filters", () => {
    expect(buildExploreHref({})).toBe("/explore");
  });
});

describe("modelCountLabel", () => {
  it("uses Czech plurals and an optional total", () => {
    expect(modelCountLabel(1)).toBe("1 model");
    expect(modelCountLabel(3)).toBe("3 modely");
    expect(modelCountLabel(11)).toBe("11 modelů");
    expect(modelCountLabel(1, 4)).toBe("1 model z 4");
    expect(modelCountLabel(3, 4)).toBe("3 modely z 4");
    expect(modelCountLabel(4, 4)).toBe("4 modely");
  });
});

describe("modelRangeLabel", () => {
  it("formats a result range", () => {
    expect(modelRangeLabel(0, 12, 120)).toBe("1–12 z 120");
    expect(modelRangeLabel(12, 12, 120)).toBe("13–24 z 120");
    expect(modelRangeLabel(0, 12, 4)).toBe("1–4 z 4");
    expect(modelRangeLabel(0, 12, 0)).toBe("0 modelů");
  });
});