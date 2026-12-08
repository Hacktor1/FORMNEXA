import { describe, expect, it } from "vitest";
import {
  formatBytes,
  formatDate,
  modelCountLabel,
  modelRangeLabel,
} from "./format";

describe("locale-aware formatting", () => {
  it("pluralizes Czech counts with Intl", () => {
    expect(modelCountLabel(0, undefined, "cs")).toBe("0 modelů");
    expect(modelCountLabel(1, undefined, "cs")).toBe("1 model");
    expect(modelCountLabel(2, undefined, "cs")).toBe("2 modely");
    expect(modelCountLabel(5, undefined, "cs")).toBe("5 modelů");
    expect(modelCountLabel(11, undefined, "cs")).toBe("11 modelů");
    expect(modelCountLabel(21, undefined, "cs")).toBe("21 model");
    expect(modelCountLabel(22, undefined, "cs")).toBe("22 modely");
    expect(modelCountLabel(101, undefined, "cs")).toBe("101 model");
  });

  it("keeps the total separate from the count", () => {
    expect(modelCountLabel(1, 4, "cs")).toBe("1 model z 4");
    expect(modelCountLabel(3, 4, "cs")).toBe("3 modely z 4");
    expect(modelCountLabel(1, 4, "en")).toBe("1 model of 4");
  });

  it("formats ranges with the selected locale", () => {
    expect(modelRangeLabel(0, 12, 120, "cs")).toBe("1–12 z 120");
    expect(modelRangeLabel(12, 12, 120, "cs")).toBe("13–24 z 120");
    expect(modelRangeLabel(0, 12, 120, "en")).toBe("1–12 of 120");
    expect(modelRangeLabel(0, 12, 0, "cs")).toBe("0 modelů");
  });

  it("formats file sizes with Intl", () => {
    expect(formatBytes(0, "en")).toBe("0 B");
    expect(formatBytes(1024, "cs")).toBe("1 KB");
    expect(formatBytes(1024 * 1024, "en")).toBe("1 MB");
  });

  it("formats dates in the requested locale", () => {
    const value = "2026-01-01T12:00:00.000Z";
    expect(formatDate(value, "en")).toMatch(/January/);
    expect(formatDate(value, "cs")).toMatch(/ledna/);
    expect(formatDate(null, "en")).toBe("—");
    expect(formatDate("not-a-date", "cs")).toBe("—");
  });
});