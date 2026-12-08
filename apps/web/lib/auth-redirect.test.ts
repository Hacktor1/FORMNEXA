import { describe, expect, it } from "vitest";

import { safeNextFromParams, safeNextPath } from "./auth-redirect";

describe("safeNextPath", () => {
  it("preserves a safe local destination", () => {
    expect(safeNextPath("/explore?page=2")).toBe("/explore?page=2");
    expect(safeNextPath("/explore#models")).toBe("/explore#models");
  });

  it("rejects external and protocol-relative destinations", () => {
    expect(safeNextPath("https://evil.example/steal")).toBe("/");
    expect(safeNextPath("//evil.example/steal")).toBe("/");
    expect(safeNextPath("https://example.com")).toBe("/");
  });

  it("rejects JavaScript and backslash tricks", () => {
    expect(safeNextPath("javascript:alert(1)")).toBe("/");
    expect(safeNextPath("/\\evil.example")).toBe("/");
    expect(safeNextPath("/%5cevil.example")).toBe("/%5cevil.example");
  });

  it("rejects auth pages and missing values", () => {
    expect(safeNextPath("/login?next=/explore")).toBe("/");
    expect(safeNextPath("/forgot-password")).toBe("/");
    expect(safeNextPath("")).toBe("/");
    expect(safeNextPath(undefined)).toBe("/");
  });

  it("supports a custom fallback and redirect aliases", () => {
    expect(safeNextPath("/login", "/cs/explore")).toBe("/cs/explore");
    expect(safeNextFromParams({ redirect: "/explore?q=a" })).toBe("/explore?q=a");
    expect(safeNextFromParams({ next: ["/explore", "/other"] })).toBe("/explore");
  });
});