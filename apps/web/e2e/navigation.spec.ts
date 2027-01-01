import { expect, test } from "@playwright/test";

for (const path of ["/", "/cs"]) {
  test(`navigation fits mobile and tablet widths at ${path}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto(path);
    for (const width of [320, 390, 1024]) {
      await page.setViewportSize({ width, height: 812 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    }
    await page.setViewportSize({ width: 320, height: 812 });
    const toggle = page.locator('[aria-controls="mobile-navigation"]');
    await toggle.press("Enter");
    await expect(page.locator("#mobile-navigation")).toBeVisible();
    await page.keyboard.press("Tab");
    await page.keyboard.press("Escape");
    await expect(toggle).toBeFocused();
    await expect(toggle).toHaveAttribute("aria-expanded", "false");
  });
}
