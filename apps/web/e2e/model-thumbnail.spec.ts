import { expect, test } from "@playwright/test";

test("unavailable CDN thumbnails fall back without breaking discovery", async ({ page }) => {
  await page.route("**/_next/image?**", (route) =>
    route.fulfill({ status: 404, contentType: "text/plain", body: "missing" }),
  );
  for (const prefix of ["", "/cs"]) {
    await page.goto(`${prefix}/explore`);
    const card = page.locator("article").filter({
      has: page.locator(`a[href^='${prefix}/models/']`),
    }).first();
    await expect(card).toBeVisible();
    await card.scrollIntoViewIfNeeded();
    await expect(card.getByTestId("model-thumbnail-placeholder")).toBeVisible();
    await card.locator(`a[href^='${prefix}/models/']`).first().click();
    await expect(page.locator("h1")).toBeVisible();
    await expect(page.getByTestId("model-thumbnail-placeholder").first()).toBeVisible();
  }
});

test("available CDN thumbnails still render", async ({ page }) => {
  const png = Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aHvoAAAAASUVORK5CYII=",
    "base64",
  );
  await page.route("**/_next/image?**", (route) =>
    route.fulfill({ status: 200, contentType: "image/png", body: png }),
  );
  await page.goto("/explore");
  const card = page.locator("article").filter({
    has: page.locator("a[href^='/models/']"),
  }).first();
  await card.scrollIntoViewIfNeeded();
  const image = card.getByRole("img").first();
  await expect(image).toBeVisible();
  await expect.poll(() =>
    image.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0),
  ).toBe(true);
  await expect(card.getByTestId("model-thumbnail-placeholder")).toHaveCount(0);
});
