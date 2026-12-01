// Renders the real page in Chromium. Skipped when Playwright is not installed.
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import { readFileSync, existsSync } from "node:fs";
import { extname, join } from "node:path";
import { createRequire } from "node:module";

const WEB = new URL("../web/", import.meta.url).pathname;
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json" };
let pw = null;
try { pw = createRequire(import.meta.url)("playwright"); } catch { /* not installed */ }
const skip = pw ? false : "playwright not installed";

let server, base, browser;
before(async () => {
  if (!pw) return;
  server = http.createServer((q, r) => {
    const f = join(WEB, q.url.split("?")[0] === "/" ? "index.html" : q.url.split("?")[0]);
    if (!f.startsWith(WEB) || !existsSync(f)) { r.writeHead(404).end(); return; }
    r.writeHead(200, { "content-type": TYPES[extname(f)] ?? "text/plain" }).end(readFileSync(f));
  }).listen(0);
  base = `http://localhost:${server.address().port}/`;
  browser = await pw.chromium.launch();
});
after(async () => { await browser?.close(); server?.close(); });

async function open(url, scheme = "light") {
  const ctx = await browser.newContext({ colorScheme: scheme, viewport: { width: 1100, height: 900 } });
  const page = await ctx.newPage();
  const errors = [], reqs = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("console", m => { if (m.type() === "error" && !/fonts\.g|net::/.test(m.text())) errors.push(m.text()); });
  page.on("request", r => reqs.push(r.url()));
  await page.goto(base + url);
  await page.waitForSelector(".board");
  return { page, errors, reqs, ctx };
}

test("free view: top 3, locked rows, never requests gated JSON", { skip }, async () => {
  const { page, errors, reqs, ctx } = await open("");
  assert.equal(await page.locator("#matrix tbody tr:not(.locked)").count(), 3);
  assert.ok(await page.locator("tr.locked").count() > 0);
  assert.equal(reqs.filter(u => u.includes(".paid.json")).length, 0);
  assert.equal(await page.locator(".whatif.locked-panel").count(), 1);
  assert.deepEqual(errors, []); await ctx.close();
});
test("preview pass: all drivers, what-if is labelled assumed and reacts", { skip }, async () => {
  const { page, errors, ctx } = await open("?pass=1");
  assert.ok(await page.locator("#matrix tbody tr").count() >= 20);
  assert.match(await page.locator(".assumed").innerText(), /not fitted/i);
  const before = await page.locator("#matrix tbody tr:first-child td.win").innerText();
  await page.locator("#s-rain_pct").fill("100");
  await page.waitForTimeout(300);
  const after = await page.locator("#matrix tbody tr:first-child td.win").innerText();
  assert.notEqual(before, after);
  assert.deepEqual(errors, []); await ctx.close();
});
test("scorecard is honest about baseline parity; unmeasured metrics are named", { skip }, async () => {
  const { page, ctx } = await open("?pass=1");
  assert.match(await page.locator("#scorecard").innerText(), /Same as the baseline/);
  assert.match(await page.locator(".takeaways").innerText(), /tyre degradation/i);
  await ctx.close();
});
test("session switcher, under-the-hood drawer, dark theme, no betting copy", { skip }, async () => {
  const { page, ctx } = await open("", "dark");
  for (const t of ["Pre-weekend", "Practice", "Quali", "Race / scorecard"]) assert.ok(await page.getByRole("button", { name: t }).count());
  await page.getByText("Under the hood").click();
  assert.match(await page.locator("details.hood").innerText(), /Model:/);
  await page.getByRole("button", { name: "Race / scorecard" }).click();
  await page.waitForSelector("text=FINAL SCORECARD");
  const bg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  assert.equal(bg, "rgb(17, 18, 20)");
  assert.doesNotMatch(await page.locator("body").innerText(), /\b(bet|betting|odds|wager|stake)\b/i);
  await ctx.close();
});
