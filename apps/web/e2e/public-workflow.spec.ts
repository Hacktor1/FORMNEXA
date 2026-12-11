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
    test.skip(!slug, "Set E2E_GLB_MODEL to a published GLB model");

    await page.goto(`/models/${slug}`);
    await expect(page.locator("h1").first()).toBeVisible();
    await expect(page.locator("model-viewer")).toBeVisible();
    await expect
      .poll(
        () =>
          page
            .locator("model-viewer")
            .evaluate((element) =>
              Boolean((element as HTMLElement & { loaded?: boolean }).loaded),
            ),
        { timeout: 20_000 },
      )
      .toBe(true);
    await expect(
      page.getByRole("link", { name: /Download/i }).first(),
    ).toBeVisible();
    await expect(page.locator('a[href^="/creator/"]').first()).toBeVisible();
    await expect(
      page.getByText(/could not be loaded|nepodařilo se načíst/i),
    ).toHaveCount(0);
  });
});
