import { readFile } from "node:fs/promises";
import { test, expect } from "@playwright/test";

test("an older release forks into a private Czech draft with locked attribution", async ({ page, baseURL }) => {
  test.skip(!process.env.CI && !process.env.E2E_FORK_FIXTURE, "Requires the disposable browser fixture");
  if (!baseURL || new URL(baseURL).hostname !== "127.0.0.1" || !process.env.RUNNER_TEMP) {
    throw new Error("Only the isolated loopback browser app can use the fixture");
  }
  await page.goto("/projects/browser-frame");
  await page.locator("#v1 summary").first().click();
  await expect(page.locator("#v1")).toContainText("First frame");
  await expect(page.locator("#v2")).toContainText("Second frame");
  await expect(page.getByRole("link", { name: "Sign in to fork" })).toBeVisible();
  const data = JSON.parse(await readFile(process.env.RUNNER_TEMP + "/fnx-browser/maker.json", "utf8"));
  const login = await page.request.post("/api/auth/login", { data, maxRedirects: 0 });
  expect(login.status()).toBe(200);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/cs/creator/browser-maker");
  await page.getByRole("button", { name: "Sledovat autora" }).click();
  await expect(page.getByRole("button", { name: "Přestat sledovat" })).toBeVisible();
  await page.goto("/cs/workspace");
  const feed = page.getByRole("region", { name: "Sledovaní autoři" });
  await feed.getByRole("link", { name: /Second frame/ }).click();
  await page.waitForURL("**/cs/projects/browser-frame");
  const discussion = page.getByRole("region", { name: "Diskuse" });
  await discussion.locator('select[name="version"]').selectOption("1");
  await discussion.locator("textarea[name=body]").fill("Jaký materiál?");
  await discussion.getByRole("button", { name: "Odeslat komentář" }).click();
  await discussion.getByRole("button", { name: "Odpovědět" }).click();
  await discussion.locator("textarea[name=body]").fill("Materiál PLA");
  await discussion.getByRole("button", { name: "Odeslat komentář" }).click();
  await expect(discussion.getByText("Materiál PLA")).toBeVisible();
  page.once("dialog", (dialog) => dialog.accept());
  await discussion.getByRole("button", { name: "Skrýt" }).first().click();
  await expect(discussion.getByText("Začněte diskusi.")).toBeVisible();
  await page.locator("#v1 summary").first().press("Enter");
  await page.getByRole("button", { name: "Odvodit tuto verzi" }).click();
  await page.waitForURL("**/cs/workspace/projects/*/edit");
  await expect(page.locator('input[name="title"]')).toHaveValue("First frame");
  await expect(page.locator('select[name="license_id"]')).toBeDisabled();
  await expect(page.getByText(/@browser-maker/).first()).toBeVisible();
  await expect(page.locator('a[href="/cs/projects/browser-frame#v1"]')).toBeVisible();
  const slug = new URL(page.url()).pathname.split("/").at(-2);
  expect((await page.request.get("/api/projects/" + slug)).status()).toBe(404);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
