import { readFile } from "node:fs/promises";
import { test, expect } from "@playwright/test";

test("an older release forks into a private Czech draft with locked attribution", async ({ page, baseURL }) => {
  test.setTimeout(75000);
  page.setDefaultTimeout(10000);
  test.skip(!process.env.CI && !process.env.E2E_FORK_FIXTURE, "Requires the disposable browser fixture");
  if (!baseURL || new URL(baseURL).hostname !== "127.0.0.1" || !process.env.RUNNER_TEMP) {
    throw new Error("Only the isolated loopback browser app can use the fixture");
  }
  await page.goto("/projects/browser-frame");
  await page.locator("#v1 summary").first().click();
  await expect(page.locator("#v1")).toContainText("First frame");
  await expect(page.locator("#v2")).toContainText("Second frame");
  await page.locator("#v1 details summary").click();
  const [original] = await Promise.all([
    page.waitForEvent("download"),
    page.locator('#v1 a[href*="/files/0/download"]').click(),
  ]);
  const bytes = await readFile(await original.path());
  expect(bytes.length).toBeGreaterThan(0);
  await expect(page.getByRole("link", { name: "Sign in to fork" })).toBeVisible();
  const data = JSON.parse(await readFile(process.env.RUNNER_TEMP + "/fnx-browser/maker.json", "utf8"));
  const login = await page.request.post("/api/auth/login", { data, maxRedirects: 0 });
  expect(login.status()).toBe(200);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/cs/account");
  await page.getByText("Osobní údaje", { exact: true }).click();
  await page.getByLabel("Aktuální heslo k účtu").fill(data.password);
  const exported = page.waitForEvent("download");
  await page.getByRole("button", { name: "Stáhnout JSON" }).click();
  const file = await exported;
  const metadata = JSON.parse(await readFile(await file.path(), "utf8"));
  expect(metadata.email === data.email).toBe(true);
  expect(Object.keys(metadata)).not.toContain("password_hash");
  await file.delete();
  await page.goto("/cs/models/smart-lock");
  await page.getByText("Nahlásit obsah", { exact: true }).click();
  await page.locator("select[name=reason]").selectOption("spam");
  await page.getByRole("button", {name:"Odeslat hlášení"}).click();
  await expect(page.getByText("Hlášení jsme přijali ke kontrole.")).toBeVisible();
  await page.goto("/cs/account");
  await page.getByText("Moje hlášení",{exact:true}).click();
  await expect(page.getByText(/Čeká na kontrolu/)).toBeVisible();
  await page.goto("/cs/models/smart-lock");
  await page.getByText("Uložit do sbírky", { exact: true }).click();
  await page.getByLabel("Nová soukromá sbírka").fill("Dílna");
  await page.getByRole("button", { name: "Vytvořit a uložit" }).click();
  await expect(page.getByText("Soukromá · 1")).toBeVisible();
  await page.goto("/cs/workspace");
  await expect(page.getByRole("region", { name: "Aktivita veřejných projektů" })).toBeVisible();
  await page.getByText("Oznámení", { exact: true }).click();
  const releases = page.getByRole("checkbox", { name: "Vydání sledovaných autorů" });
  await expect(releases).not.toBeChecked();
  await releases.click();
  await expect(releases).toBeChecked();
  await page.reload();
  await page.getByText("Oznámení", { exact: true }).click();
  await expect(releases).toBeChecked();
  await page.getByText("Moje sbírky", { exact: true }).click();
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Zveřejnit na profilu" }).click();
  await expect(page.getByText("Veřejná · 1")).toBeVisible();
  await page.goto("/creator/frame-maker");
  await expect(page.getByRole("link", { name: "Smart Door Lock" })).toBeVisible();
  await page.goto("/cs/creator/browser-maker");
  await page.getByRole("button", { name: "Sledovat autora" }).click();
  await expect(page.getByRole("button", { name: "Přestat sledovat" })).toBeVisible();
  await page.goto("/cs/workspace");
  const feed = page.getByRole("region", { name: "Sledovaní autoři" });
  await feed.getByRole("link", { name: /Second frame/ }).click();
  await page.waitForURL("**/cs/projects/browser-frame");
  await page.getByText("Porovnat vydání", { exact: true }).click();
  await expect(page.getByText("Přidáno", { exact: true })).toBeVisible();
  await page.getByLabel("Výchozí vydání").selectOption("2");
  await page.getByLabel("Cílové vydání").selectOption("1");
  await expect(page.getByText("Odebráno", { exact: true })).toBeVisible();
  const discussion = page.getByRole("region", { name: "Diskuse" });
  await discussion.getByLabel("Typ příspěvku").selectOption("suggestion");
  await discussion.locator('select[name="version"]').selectOption("1");
  await discussion.locator("textarea[name=body]").fill("Jaký materiál?");
  await discussion.getByRole("button", { name: "Odeslat komentář" }).click();
  await expect(discussion.locator("span").filter({ hasText: /^Návrh$/ })).toBeVisible();
  await discussion.getByLabel("Zobrazit příspěvky").selectOption("suggestion");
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
  await page.getByText("3D Studio · Samostatný díl").click();
  await page.getByLabel("Šířka (mm)").fill("62");
  const [model]=await Promise.all([page.waitForEvent("download"),page.getByRole("button",{name:"Export STL"}).click()]);
  const solid=await readFile(await model.path());
  expect(solid.length).toBe(684);
  expect(solid.readFloatLE(96)).toBe(-31);
  const [saved]=await Promise.all([page.waitForEvent("download"),page.getByRole("button",{name:"Uložit JSON"}).click()]);
  await page.getByLabel("Šířka (mm)").fill("0");
  await expect(page.getByRole("button",{name:"Export STL"})).toBeDisabled();
  await page.getByLabel("Otevřít díl z JSON").setInputFiles(await saved.path());
  await expect(page.getByLabel("Šířka (mm)")).toHaveValue("62");
  await expect(page.locator('input[name="title"]')).toHaveValue("First frame");
  await expect(page.locator('select[name="license_id"]')).toBeDisabled();
  await expect(page.getByText(/@browser-maker/).first()).toBeVisible();
  await expect(page.locator('a[href="/cs/projects/browser-frame#v1"]')).toBeVisible();
  await page.getByRole("button", { name: "Zkopírovat do konceptu" }).click();
  await expect(page.getByText("Již přidáno", { exact: true })).toBeVisible();
  const slug = new URL(page.url()).pathname.split("/").at(-2);
  expect((await page.request.get("/api/projects/" + slug)).status()).toBe(404);
  const files = await (await page.request.get("/api/projects/me/" + slug + "/assets")).json();
  const copied = await page.request.get(files.assets[0].download_url);
  expect(copied.status()).toBe(200);
  expect((await copied.body()).equals(bytes)).toBe(true);
  const session = await (await page.request.get("/api/auth/session")).json();
  const headers = { "X-CSRF-Token": session.csrf_token };
  const edit = "/api/projects/me/" + slug;
  expect((await page.request.patch(edit, { headers, data: { visibility: "public" } })).status()).toBe(200);
  expect((await page.request.post(edit + "/publish", { headers })).status()).toBe(200);
  await page.reload();
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Ponechat v historii" }).click();
  const restore = page.getByRole("button", { name: "Obnovit v projektu" });
  await expect(restore).toBeVisible();
  const active = await (await page.request.get("/api/projects/" + slug + "/assets")).json();
  expect(active.assets).toHaveLength(0);
  const historical = await page.request.get("/api/projects/" + slug + "/releases/1/files/0/download");
  expect((await historical.body()).equals(bytes)).toBe(true);
  await restore.click();
  await expect(page.getByRole("button", { name: "Ponechat v historii" })).toBeVisible();
  await page.reload();
  const previous = page.locator("#v2");
  await previous.locator("summary").first().click();
  await previous.getByLabel("Veřejná poznámka k vydání").fill("Archiv příloh");
  await previous.getByRole("button", { name: "Uložit poznámku" }).click();
  await expect(previous.getByText("Uloženo", { exact: true })).toBeVisible();
  page.once("dialog", (d) => d.accept());
  await previous.getByRole("button", { name: "Obnovit jako nové vydání" }).click();
  await expect(page.locator("#v4")).toBeVisible();
  await page.locator("#v4 summary").first().click();
  await expect(page.getByText("Obnoveno z v2")).toBeVisible();
  await expect(page.locator("#v2")).toContainText("Archiv příloh");
  const editPath = new URL(page.url()).pathname;
  await page.goto(editPath.replace(/^\/cs\//, "/"));
  await page.getByText("3D Studio · Single part").click();
  await page.getByLabel("Part shape").selectOption("round");
  const [round]=await Promise.all([page.waitForEvent("download"),page.getByRole("button",{name:"Export STL"}).click()]);
  const cylinder=await readFile(await round.path());
  expect(cylinder.readUInt32LE(80)).toBe(252);
  const attachments = [
    {name:"housing.stl",buffer:cylinder},
    {name:"Lamp.kicad_sch",buffer:Buffer.from('(kicad_sch (version 20231120) (generator "fixture") (lib_symbols))')},
    {name:"Lamp.kicad_mod",buffer:Buffer.from('(footprint "Lamp" (version 20240108) (layer "F.Cu"))')},
    {name:"lamp.hex",buffer:Buffer.from(":0100000000FF\n:00000001FF\n")},
    {name:"Lamp.kicad_pcb",buffer:Buffer.from('(kicad_pcb (version 20240108) (generator "fixture") (layers (0 "F.Cu" signal)))')},
  ];
  for(const attachment of attachments){
    await expect(page.locator('input[type=file][name=file]')).toBeEnabled();
    await page.locator('input[type=file][name=file]').setInputFiles({...attachment,mimeType:"application/octet-stream"});
    await page.getByRole("button",{name:"Upload",exact:true}).click();
    await expect(page.getByText(attachment.name+" · ",{exact:false}).first()).toBeVisible();
  }
  await page.getByText("Electronics and BOM", { exact: true }).click();
  await page.getByLabel("Board revision",{exact:true}).fill("Board-A");
  await page.getByLabel("Firmware", { exact: true }).fill("lamp-v1");
  await page.getByRole("button", {name:"Save electronics"}).click();
  await expect(page.getByText(/Check revision and firmware target/)).toBeVisible();
  await page.goto(editPath);
  const editor = page.getByText("Elektronika a kusovník", {exact:true});
  await editor.click();
  await page.getByLabel("Revize desky").fill("Board-A");
  await page.getByLabel("PCB", {exact:true}).fill("Lamp.kicad_pcb");
  await page.getByLabel("Firmware", {exact:true}).fill("lamp-v1");
  await page.getByLabel("Cílová platforma").fill("Lamp-01");
  await page.getByLabel("Dokumentace", {exact:true}).fill("Kontrola LED · note 1");
  await page.getByRole("button",{name:"Přidat součástku"}).click();
  await page.getByLabel("Pozice", {exact:true}).fill("r1, R2");
  await page.getByLabel("Označení dílu").fill("LED-xY");
  await page.getByLabel(/Neosazovat/).check();
  const saveBoard=page.getByRole("button",{name:"Uložit elektroniku"});
  await saveBoard.click();
  await expect(page.getByText(/Každá pozice musí být jedinečná/)).toBeVisible();
  const applyCsv=async(name:string,headers:string[])=>{
    await page.getByText("Importovat CSV",{exact:true}).click();
    await page.getByLabel("Soubor CSV").setInputFiles("e2e/fixtures/"+name+".csv");
    const selects=page.locator("label").filter({hasText:/CSV ·/}).locator("select");
    for(const [i,label] of headers.entries())await selects.nth(i).selectOption({label});
    await expect(page.getByLabel("Náhled importu")).toContainText(name==="kicad"?"DNP":"osadit");
    await page.getByRole("button",{name:"Nahradit řádky ve formuláři"}).click();
  };
  await applyCsv("kicad",["Reference","Value","Qty","DNP","Manufacturer"]);
  await page.getByText("Katalogové údaje",{exact:true}).click();
  await page.getByLabel("Parametry",{exact:true}).fill("Warm white · 3 V");
  await page.getByLabel("Životní cyklus").selectOption("active");
  await expect(page.getByLabel("Počet kusů",{exact:true})).toHaveValue("2");
  await saveBoard.click();
  await expect(page.locator("#v5")).toBeVisible();
  await expect(page.getByText("Změny uloženy", {exact:true})).toBeVisible();
  await page.getByLabel("Revize pro firmware").fill("Board-B");
  await page.getByLabel("Revize desky").fill("Board-B");
  await applyCsv("fusion",["Designators","Part Number","Count","Not fitted"]);
  await expect(page.getByLabel("Označení dílu",{exact:true})).toHaveValue("LED-xZ");
  await saveBoard.click();
  await expect(page.locator("#v6")).toBeVisible();
  for(const [version,board] of [[7,"Board-B"],[8,"Board-A"]] as const){
    await page.getByText("Návod k sestavení",{exact:true}).first().click();
    await page.getByLabel("Revize pro návod").fill(board);
    await page.getByLabel("Název kroku").fill("LED · "+board);
    await page.getByRole("textbox",{name:"Postup",exact:true}).fill("Zkontrolujte LED");
    await page.getByRole("button",{name:"Uložit návod"}).click();
    await expect(page.locator("#v"+version)).toBeVisible();
  }
  for(const prefix of ["", "/cs"]){
    await page.goto(prefix+"/projects");
    await page.getByText(prefix?"Hledat součástky":"Search components",{exact:true}).click();
    await page.getByLabel(prefix?"Díl, výrobce nebo parametr":"Part, manufacturer or specification").fill("LED-xZ");
    await page.getByRole("button",{name:prefix?"Najít díl":"Find part"}).click();
    const found=page.locator('a[href="'+prefix+"/projects/"+slug+'#v8"]');
    await expect(found).toContainText("Board-B");
    await found.click();
    const compare=page.getByText(prefix?"Porovnat vydání":"Compare releases",{exact:true});
    await compare.click();
    const review=compare.locator("..");
    await expect(review).toContainText("Board-B → Board-A");
    await expect(review).toContainText(prefix?"Znovu ověřte":"Recheck");
    await review.locator("select").first().selectOption("5");
    await expect(review).toContainText("Board-A → Board-B");
    await expect(review).toContainText(prefix?"Kusovník":"Bill of materials");
    for(const version of [7,8]){
      const guide=page.locator("#v"+version);
      await guide.locator("summary").first().click();
      await expect(guide).toContainText((prefix?"Návod k sestavení":"Build guide")+" · v"+version);
      const step=guide.getByRole("checkbox",{name:version===7?/LED · Board-B/:/LED · Board-A/});
      await step.check();
      await expect(step).toBeChecked();
      await expect(guide.getByText(prefix?/Revize návodu/:/Guide revision/)).toHaveCount(version===7?0:1);
    }
    const old=page.locator("#v5");
    await old.locator("summary").first().click();
    for(const label of [prefix?"Kusovník":"Bill of materials",prefix?"Neosazovat":"Do not populate","Board-A","Kontrola LED · note 1","r1, R2","LED-xY","Lamp.kicad_pcb","lamp-v1"]){
      await expect(old).toContainText(label);
    }
    await expect(old).not.toContainText("LED-xZ");
    await old.getByText(prefix ? /Katalog součástek/ : /Component catalog/).click();
    await old.getByRole("searchbox").fill("Demo, Lab");
    await expect(old.getByRole("article")).toContainText("Warm white · 3 V");
    await expect(old.getByRole("article")).toContainText("DNP 2");
    const current=page.locator("#v6");
    await current.locator("summary").first().click();
    await expect(current).toContainText("Board-B");
    await expect(current).toContainText("LED-xZ");
    if(!prefix){
      await old.getByText(/File manifest/).click();
      for(const attachment of attachments){
        const [download]=await Promise.all([page.waitForEvent("download"),old.getByRole("link",{name:new RegExp(attachment.name)}).click()]);
        expect((await readFile(await download.path())).equals(attachment.buffer)).toBe(true);
      }
    }
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await page.setViewportSize({width:320,height:844});
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
    await page.setViewportSize({width:390,height:844});
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.goto("/cs/account");
  await page.getByText("Osobní údaje", { exact: true }).click();
  await page.getByLabel("Aktuální heslo k účtu").fill(data.password);
  const archive = page.waitForEvent("download");
  await page.getByRole("button", { name: "Stáhnout ZIP se soubory" }).click();
  const zip = await archive;
  const packed = await readFile(await zip.path());
  expect(packed.subarray(0, 2).toString()).toBe("PK");
  expect(packed.includes(bytes)).toBe(true);
  expect(packed.includes(Buffer.from("account.json"))).toBe(true);
  await zip.delete();
  // Only the isolated browser fixture's secondary user can reach this step.
  expect(metadata.creator.slug).toBe("frame-maker");
  await page.getByText("Odstranit účet", { exact: true }).click();
  await page.getByLabel("Heslo pro odstranění").fill(data.password);
  await page.getByLabel("Napište DELETE").fill("DELETE");
  page.once("dialog", dialog => dialog.accept());
  await page.getByRole("button", { name: "Trvale odstranit účet" }).click();
  await page.waitForURL("**/cs/login");
  expect((await page.request.get("/api/workspace")).status()).toBe(401);
  expect((await page.request.get("/api/projects/browser-frame")).status()).toBe(200);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
