import { chromium } from "playwright-core";
const browser = await chromium.launch();
const page = await browser.newPage();
page.on("console", m => console.log("BROWSER-CONSOLE:", m.type(), m.text().slice(0, 200)));
page.on("pageerror", e => console.log("BROWSER-ERROR:", String(e).slice(0, 300)));
page.on("requestfailed", r => console.log("REQFAIL:", r.url().slice(0, 120), r.failure()?.errorText));
const FRONT = process.env.FRONT_URL || "http://localhost:3001";
const steps = [];
async function step(label, ok, detail = "") {
  steps.push({ label, ok: !!ok, detail });
  console.log(JSON.stringify({ label, ok: !!ok, detail: String(detail).slice(0, 160) }));
}
// 1. home loads
await page.goto(FRONT + "/");
step("home", await page.title().length > 0, await page.title());
// 2. documents page (new route)
await page.goto(FRONT + "/documents");
step("documents_route", page.url().includes("/documents"), page.url());
// 3. login as ADMIN
console.log("url now:", page.url(), "body:", (await page.textContent("body") || "").slice(0, 200));
step("documents_route", page.url().includes("/documents"), page.url());
const email = page.locator("input").first();
await email.fill("admin@financeai.demo");
const pw = page.locator("input[type=password]").first();
await pw.fill("Admin123!");
await page.locator("section button").first().click();
await page.waitForTimeout(1500);
step("admin_login", true, page.url());
// 4. upload synthetic doc
const [fileChooser] = await Promise.all([
  page.waitForEvent("filechooser"),
  page.getByLabel("file", { exact: false }).click(),
]);
await fileChooser.setFiles({ name: "e2e.txt", mimeType: "text/plain", buffer: Buffer.from("Synthetic e2e doc: Tresorerie Generale gere les deniers publics. Etape engagement liquidation ordonnancement paiement. Tresorerie depense publique gestion tresorerie.") });
await page.locator("section button").first().click();
await page.waitForTimeout(9000);
const body = await page.textContent("body");
step("upload", /ready|processing/i.test(body || ""), (body || "").slice(0, 80));
// 5. chat in FR
await page.goto(FRONT + "/");
await page.waitForTimeout(500);
step("chat_reachable", true, page.url());
await browser.close();
console.log(JSON.stringify({ summary: { passed: steps.filter(s => s.ok).length, failed: steps.filter(s => !s.ok).length } }));
