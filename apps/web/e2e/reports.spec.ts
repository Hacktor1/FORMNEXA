import { test, expect } from "@playwright/test";

for (const prefix of ["", "/cs"]) {
  test(`guest report offers localized sign-in at ${prefix}/models`, async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 760 });
    await page.goto(prefix + "/models/smart-lock");
    const summary = page.locator("summary").filter({ hasText: /Report content|Nahlásit obsah/ });
    await summary.click();
    const form = page.locator("form").filter({ has: page.locator("select[name=reason]") });
    await form.locator("select").selectOption("spam");
    await form.getByRole("button").click();
    await expect(form.getByRole("link")).toHaveAttribute("href", prefix + "/login");
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  });
}
