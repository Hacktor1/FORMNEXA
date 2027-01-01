import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";

test.describe("public model workflow", () => {
  test("explore -> public detail -> download/creator -> Czech", async ({
    page,
  }) => {
    await page.goto("/explore");
    await expect(
      page.getByRole("heading", { name: /Search and browse models/i }),
    ).toBeVisible();

    const firstCardLink = page.locator("article a[href^='/models/']").first();
    await expect(firstCardLink).toBeVisible();
    const href = await firstCardLink.getAttribute("href");
    expect(href).toMatch(/^\/models\/[^/]+$/);

    await firstCardLink.click();
    await expect(page.locator("h1").first()).toBeVisible();
    await expect(
      page.getByRole("heading", {
        name: /Files and formats|Soubory a formáty/i,
      }),
    ).toBeVisible();

    await page.goto(`/cs${href}`);
    await expect(page.locator("h1").first()).toBeVisible();
    await expect(
      page.getByText(/Soubory a formáty|Files and formats/).first(),
    ).toBeVisible();
  });

  test("public GLB detail, download and preview", async ({ page }) => {
    const slug = process.env.E2E_GLB_MODEL;
    const expected = process.env.E2E_GLB_EXPECTED;
    if (process.env.CI && (!slug || !expected)) {
      throw new Error("CI requires a published GLB and the original fixture bytes");
    }
    test.skip(!slug, "Set E2E_GLB_MODEL to a published GLB model");

    await page.goto(`/models/${slug}`);
    await expect(page.locator("h1").first()).toBeVisible();
    // The viewer is a client-only dynamic import. Include hydration in the
    // same readiness budget as decoding instead of a separate 5s mount gate.
    const viewer = page.locator("model-viewer");
    await expect(async () => {
      expect(await viewer.isVisible()).toBe(true);
      expect(await viewer.evaluate(element =>
        (element as HTMLElement & { loaded?: boolean }).loaded
      )).toBe(true);
    }).toPass({ timeout: 20_000 });
    await expect(
      page.getByText(/could not be loaded|nepodařilo se načíst/i),
    ).toHaveCount(0);
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("link", { name: /Download/i }).first().click(),
    ]);
    expect(await download.failure()).toBeNull();
    const bytes = await readFile(await download.path());
    expect(bytes.subarray(0, 4).toString()).toBe("glTF");
    if (expected) expect(bytes.equals(await readFile(expected))).toBe(true);

    await page.locator('a[href^="/creator/"]').first().click();
    await expect(page).toHaveURL(/\/creator\/[^/]+$/);
    await expect(page.locator("h1").first()).toBeVisible();
    if (slug === "browser-triangle") {
      await expect(page).toHaveURL(/\/creator\/browser-maker$/);
      await expect(page.locator("h1")).toHaveText("Browser Maker");
    }
  });
});

test("home search retains the search term and category when switching to Czech", async ({ page }) => {
  await page.goto("/");
  const search = page.locator("input[name=q]").first();
  await search.fill("robot");
  await search.press("Enter");
  await page.waitForURL("**/explore?**");
  await page.locator('a[href*="category="]:visible').first().click();
  await page.waitForURL("**/*category=*");
  const before = new URL(page.url()).searchParams;
  expect(before.get("category")).toBeTruthy();
  expect(before.get("q")).toBe("robot");
  await page.locator('header a[href^="/cs/explore"]:visible').first().click();
  await page.waitForURL("**/cs/explore?**");
  const after = new URL(page.url()).searchParams;
  expect(after.get("category")).toBe(before.get("category"));
  expect(after.get("q")).toBe("robot");
});
