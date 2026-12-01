// The public Pages site (docs/): dark pitwall theme, engineering noise only inside the drawer.
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import { readFileSync, existsSync } from "node:fs";
import { extname, join } from "node:path";
import { createRequire } from "node:module";

const DOCS = new URL("../../docs/", import.meta.url).pathname;
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json" };
let pw = null;
try { pw = createRequire(import.meta.url)("playwright"); } catch { /* not installed */ }
const skip = pw ? false : "playwright not installed";
let server, base, browser;
before(async () => {
  if (!pw) return;
  server = http.createServer((q, r) => {
    let f = join(DOCS, q.url.split("?")[0]);
    if (f.endsWith("/")) f += "index.html";
    if (!f.startsWith(DOCS) || !existsSync(f)) { r.writeHead(404).end(); return; }
    r.writeHead(200, { "content-type": TYPES[extname(f)] ?? "text/plain" }).end(readFileSync(f));
  }).listen(0);
  base = `http://localhost:${server.address().port}/`;
  browser = await pw.chromium.launch();
});
after(async () => { await browser?.close(); server?.close(); });

test("briefing: dark pitwall palette, engineering noise hidden in the drawer", { skip }, async () => {
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 } });
  const page = await ctx.newPage();
  await page.goto(base + "briefing/");
  await page.waitForSelector("#matrix tr", { timeout: 15000 });
  assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(13, 14, 17)");
  assert.equal(await page.locator("details#engine").evaluate(d => d.open), false);
  for (const id of ["#tags", "#audit", "#meta"]) assert.equal(await page.locator(id).isVisible(), false, `${id} visible on the front view`);
  await page.getByText("ENGINE TELEMETRY / UNDER THE HOOD").click();
  assert.equal(await page.locator("#tags").isVisible(), true);
  await ctx.close();
});
test("dashboard keeps the same palette and links to the receipts", { skip }, async () => {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto(base + "dashboard/");
  assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(13, 14, 17)");
  assert.ok(await page.getByRole("link", { name: "The receipts" }).count());
  await ctx.close();
});
test("shared site stylesheet is the dark pitwall palette", () => {
  const css = readFileSync(join(DOCS, "assets/site.css"), "utf8");
  for (const c of ["#0D0E11", "#14161B", "#232730", "#E1251B", "#E8931A", "#F4F1EA"]) assert.ok(css.includes(c), c);
});
