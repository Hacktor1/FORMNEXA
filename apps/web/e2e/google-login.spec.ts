import { expect, test } from "@playwright/test";

test("disabled Google login never loads third-party code", async ({ page, baseURL }) => {
  if (!baseURL || new URL(baseURL).hostname !== "127.0.0.1") return;
  let scripts = 0;
  await page.route("https://accounts.google.com/**", (route) => {
    scripts++;
    return route.abort();
  });
  const response = page.waitForResponse("**/api/auth/google/challenge");
  await page.goto(baseURL.replace("127.0.0.1", "localhost") + "/login");
  expect(await (await response).json()).toEqual({ enabled: false });
  await expect(page.locator("#login-email")).toBeVisible();
  expect(scripts).toBe(0);
});

test("Google popup callback respects an existing account and keeps email login accessible", async ({ page, baseURL }) => {
  if (!baseURL || new URL(baseURL).hostname !== "127.0.0.1") return;
  await page.route("**/api/auth/google/challenge", (route) => route.fulfill({
    json: { enabled: true, client_id: "test-only", nonce: "fixture" },
  }));
  await page.route("https://accounts.google.com/gsi/client", (route) => route.fulfill({
    contentType: "application/javascript",
    body: `window.google = { accounts: { id: {
      initialize(options) { this.options = options; },
      renderButton(root) {
        if (this.options.nonce !== "fixture" || this.options.auto_select) throw Error();
        const button = document.createElement("button");
        button.textContent = "Provider fixture";
        button.onclick = () => this.options.callback({ credential: "fixture" });
        root.appendChild(button);
      }
    }}};`,
  }));
  await page.route("**/api/auth/google", (route) => route.fulfill({ status: 409, json: {} }));
  await page.goto(baseURL.replace("127.0.0.1", "localhost") + "/cs/login");
  await page.getByRole("button", { name: "Provider fixture" }).click();
  await expect(page.getByRole("status")).toContainText("původní způsob");
  await expect(page.locator("#login-email")).toBeEditable();
});
