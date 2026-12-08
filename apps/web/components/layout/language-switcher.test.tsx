import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  usePathname: () => "/explore",
  useSearchParams: () => new URLSearchParams("q=robot&page=2"),
}));

import { LanguageSwitcher } from "./language-switcher";

describe("LanguageSwitcher", () => {
  it("keeps the current page and query when switching to Czech", () => {
    const html = renderToStaticMarkup(<LanguageSwitcher locale="en" />);

    expect(html).toContain("href=\"/cs/explore?q=robot&amp;page=2\"");
  });

  it("keeps the current page and query when switching back to English", () => {
    const html = renderToStaticMarkup(<LanguageSwitcher locale="cs" />);

    expect(html).toContain("href=\"/explore?q=robot&amp;page=2\"");
  });
});