// Renders the real page in Chromium. Skipped when Playwright is not installed.
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import { readFileSync, existsSync } from "node:fs";
import { extname, join } from "node:path";
import { createRequire } from "node:module";

const WEB = new URL("../web/", import.meta.url).pathname;
const FIX = new URL("./fixtures/site-data/", import.meta.url).pathname;
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json" };
let pw = null;
try { pw = createRequire(import.meta.url)("playwright"); } catch { /* not installed */ }
const skip = pw ? false : "playwright not installed";

let server, base, browser;
before(async () => {
  if (!pw) return;
  server = http.createServer((q, r) => {
    const path = q.url.split("?")[0];
    if (path === "/config.js") {   // tests pin the data folder and a support link
      r.writeHead(200, { "content-type": "text/javascript" }).end(
        `export const CONFIG = { dataBase: "fixtures", supportUrl: "https://example.test/coffee", replayUrl: "#" };`);
      return;
    }
    if (path.startsWith("/fixtures/")) {
      const g = join(FIX, path.slice("/fixtures/".length));
      if (!g.startsWith(FIX) || !existsSync(g)) { r.writeHead(404).end(); return; }
      r.writeHead(200, { "content-type": "application/json" }).end(readFileSync(g)); return;
    }
    const f = join(WEB, path === "/" ? "index.html" : path);
    if (!f.startsWith(WEB) || !existsSync(f)) { r.writeHead(404).end(); return; }
    r.writeHead(200, { "content-type": TYPES[extname(f)] ?? "text/plain" }).end(readFileSync(f));
  }).listen(0);
  base = `http://localhost:${server.address().port}/`;
  browser = await pw.chromium.launch();
});
after(async () => { await browser?.close(); server?.close(); });

async function open(url, { w = 1200, scheme = "dark" } = {}) {
  const ctx = await browser.newContext({ colorScheme: scheme, viewport: { width: w, height: 900 } });
  const page = await ctx.newPage();
  const errors = [], reqs = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("console", m => { if (m.type() === "error" && !/fonts\.g|net::/.test(m.text())) errors.push(m.text()); });
  page.on("request", r => reqs.push(r.url()));
  await page.goto(base + url);
  await page.waitForSelector(".hero, .receipts");
  return { page, errors, reqs, ctx };
}

test("everything is visible without signing in: full grid, briefing, no sign-in or payment UI", { skip }, async () => {
  const { page, errors, reqs, ctx } = await open("");
  assert.ok(await page.locator("#matrix .drv-row").count() >= 20);
  assert.ok(await page.locator(".bcard").count() >= 4);
  const text = await page.locator("body").innerText();
  assert.doesNotMatch(text, /unlock|sign in|log in|weekend pass|season pass|₹|razorpay|subscribe/i);
  assert.equal(await page.locator("dialog").count(), 0);
  for (const u of reqs) assert.ok(!/supabase|razorpay|\/api\//.test(u), `unexpected request ${u}`);
  assert.deepEqual(errors, []); await ctx.close();
});
test("support link: shown when configured, absent when not", { skip }, async () => {
  const { page, ctx } = await open("");
  const link = page.locator(".bar a.btn.primary");
  assert.equal(await link.getAttribute("href"), "https://example.test/coffee");
  assert.match(await link.innerText(), /support/i);
  await ctx.close();
  const c2 = await browser.newContext();
  await c2.route("**/config.js", r => r.fulfill({ contentType: "text/javascript", body:
    `export const CONFIG = { dataBase: "fixtures", supportUrl: "", replayUrl: "#" };` }));
  const p2 = await c2.newPage();
  await p2.goto(base); await p2.waitForSelector(".hero");
  assert.equal(await p2.locator(".bar a.btn.primary").count(), 0);
  assert.doesNotMatch(await p2.locator("footer").innerText(), /support the project/i);
  await c2.close();
});
test("dark pitwall is the default; parchment toggle works", { skip }, async () => {
  const { page, ctx } = await open("");
  assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(13, 14, 17)");
  await page.getByRole("link", { name: "Light / dark" }).click();
  assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(244, 241, 234)");
  await ctx.close();
});
test("strategy lab: what-if reacts and is labelled assumed", { skip }, async () => {
  const { page, errors, ctx } = await open("");
  assert.match(await page.locator(".assumed").innerText(), /ASSUMED, NOT FITTED/);
  const before = await page.locator("#matrix .drv-row:first-child .win").innerText();
  await page.locator("#s-rain_pct").fill("100");
  await page.waitForTimeout(300);
  assert.notEqual(before, await page.locator("#matrix .drv-row:first-child .win").innerText());
  assert.match(await page.locator("#briefing").innerText(), /TYRE STINT|TYRE DEGRADATION/i);
  assert.deepEqual(errors, []); await ctx.close();
});
test("receipts: honest cards, verified badge, no engineering noise on the front page", { skip }, async () => {
  const { page, ctx } = await open("#/receipts");
  const t = await page.locator("#receipts").innerText();
  assert.match(t, /Model call/i); assert.match(t, /Podium result/i); assert.match(t, /not the called favourite|podium picks right/i);
  const home = await open("");
  const front = await home.page.locator("main").innerText();
  for (const noisy of ["U1 GATE", "WF 24-25", "MC SAMPLING", "CONFIG 573e", "log loss"]) assert.ok(!front.includes(noisy), `${noisy} on the front page`);
  await ctx.close(); await home.ctx.close();
});
test("drawer holds the engineering detail; no betting copy anywhere", { skip }, async () => {
  const { page, ctx } = await open("");
  await page.getByText("Engine telemetry / Under the hood").click();
  assert.match(await page.locator("details.hood").innerText(), /Model:/);
  assert.doesNotMatch(await page.locator("body").innerText(), /\b(bet|bets|betting|odds on|wager|stake|bookmaker)\b/i);
  await ctx.close();
});
test("session switcher uses the pit-board labels", { skip }, async () => {
  const { page, ctx } = await open("");
  for (const t of ["PRE-WEEKEND", "POST-PRACTICE", "POST-QUALI", "SCORECARD"]) assert.ok(await page.getByRole("button", { name: t }).count());
  await page.getByRole("button", { name: /SCORECARD/ }).click();
  await page.waitForSelector("text=Race result");
  await ctx.close();
});
test("phone width: no horizontal page scroll", { skip }, async () => {
  const { page, ctx } = await open("", { w: 390 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), true);
  assert.ok(await page.locator(".tabs").isVisible());
  await ctx.close();
});
test("legal pages: terms, privacy, disclaimer with the f1db credit; no refund page", { skip }, async () => {
  for (const p of ["terms", "privacy", "disclaimer"]) assert.ok(existsSync(join(WEB, "legal", `${p}.html`)));
  assert.ok(!existsSync(join(WEB, "legal", "refunds.html")));
  const d = readFileSync(join(WEB, "legal/disclaimer.html"), "utf8");
  assert.match(d, /not affiliated with/i); assert.match(d, /CC BY 4\.0/);
});
test("the shipped site data is licence-clean and public", { skip }, async () => {
  const idx = JSON.parse(readFileSync(join(WEB, "data/index.json"), "utf8"));
  assert.ok(idx.gps.length >= 1);
  for (const g of idx.gps) for (const s of g.sessions.filter(x => x !== "race")) {
    const p = JSON.parse(readFileSync(join(WEB, "data", g.gp_id, `${s}.paid.json`), "utf8"));
    assert.equal(p.licence.commercial_ok, true, `${g.gp_id}/${s} uses non-commercial sources`);
  }
  assert.ok(!existsSync(join(WEB, "data/example")), "example data from non-clean records must not be shipped");
});
