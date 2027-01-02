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

test("search hints fit narrow EN and CS views", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  for (const path of ["/", "/cs", "/explore", "/cs/explore", "/explore?view=projects", "/cs/explore?view=projects"]) {
    await page.goto(path);
    const field = page.locator('input[name="q"]:visible').first();
    await expect(field).toBeVisible();
    expect(await field.evaluate(async (input: HTMLInputElement) => {
      await document.fonts.ready;
      const context = document.createElement("canvas").getContext("2d")!;
      const style = getComputedStyle(input);
      context.font = style.fontSize + " " + style.fontFamily;
      return context.measureText(input.placeholder).width <= input.clientWidth -
        parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    }), path).toBe(true);
  }
});

test("login panel respects reduced motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/cs/login");
  const panel = page.locator('section[aria-labelledby="auth-title"]');
  await expect(panel).toHaveCSS("animation-name", "none");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await expect(panel).toHaveCSS("animation-name", "reveal-panel");
});

test("mobile project query survives both locale switches",async({page})=>{
 await page.setViewportSize({width:390,height:844});
 await page.goto("/cs/explore?view=projects&q=Dr%C5%BE%C3%A1k&page=2");
 for(const path of ["/explore","/cs/explore"]){
 const link=page.locator('header a[href^="'+path+'?"]:visible').first();
 if(!await link.count())await page.locator('[aria-controls="mobile-navigation"]').click();
 await page.locator('a[href^="'+path+'?"]:visible').first().click();
 await page.waitForURL(u=>u.pathname===path,{timeout:6000});
 const params=new URL(page.url()).searchParams;
 expect([params.get("view"),params.get("q"),params.get("page")]).toEqual(["projects","Držák","2"]);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 }
});
