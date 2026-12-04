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
    const path = q.url.split("?")[0];
    if (path === "/config.js") {   // tests pin demo mode whatever the deployed config says
      r.writeHead(200, { "content-type": "text/javascript" }).end(
        `export const CONFIG = { mode: "demo", dataBase: "data/example", supabaseUrl: "", supabaseAnonKey: "", razorpayKeyId: "", apiBase: "", replayUrl: "#" };`);
      return;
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

test("free view: top 3, blurred placeholders, no gated JSON, no hidden driver data in the DOM", { skip }, async () => {
  const { page, errors, reqs, ctx } = await open("");
  assert.equal(reqs.filter(u => u.includes(".paid.json")).length, 0, "free view requested gated JSON");
  assert.equal(await page.locator("#matrix .drv-row").count(), 3);
  assert.ok(await page.locator(".ghost").count() === 1);
  const html = await page.content();
  for (const code of ["PIA", "VER", "LEC", "HAM", "ALB"]) assert.ok(!new RegExp(`>${code}<`).test(html), `${code} leaked into the free DOM`);
  assert.match(await page.locator(".unlock").innerText(), /₹99[\s\S]*Weekend Pass[\s\S]*₹799[\s\S]*Season Pass/i);
  assert.equal(await page.locator(".bcard.locked").count() >= 2, true);
  assert.deepEqual(errors, []); await ctx.close();
});
test("dark pitwall is the default; parchment toggle works", { skip }, async () => {
  const { page, ctx } = await open("");
  assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(13, 14, 17)");
  await page.getByRole("link", { name: "Light / dark" }).click();
  assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(244, 241, 234)");
  await ctx.close();
});
test("preview pass: full grid, full briefing, what-if reacts and is labelled assumed", { skip }, async () => {
  const { page, errors, ctx } = await open("?pass=1");
  assert.ok(await page.locator("#matrix .drv-row").count() >= 20);
  assert.ok(await page.locator(".bcard").count() >= 4);
  assert.match(await page.locator(".assumed").innerText(), /ASSUMED, NOT FITTED/);
  const before = await page.locator("#matrix .drv-row:first-child .win").innerText();
  await page.locator("#s-rain_pct").fill("100");
  await page.waitForTimeout(300);
  assert.notEqual(before, await page.locator("#matrix .drv-row:first-child .win").innerText());
  assert.match(await page.locator("#briefing").innerText(), /TYRE STINT|TYRE DEGRADATION/i);
  assert.deepEqual(errors, []); await ctx.close();
});
test("checkout modal opens with both prices and a Google/preview step", { skip }, async () => {
  const { page, ctx } = await open("");
  await page.locator(".bar .btn.primary").click();
  const dlg = page.locator("dialog#checkout");
  assert.match(await dlg.innerText(), /₹99[\s\S]*₹799/);
  await dlg.locator("button[data-product='weekend']").click();
  await page.waitForSelector(".status.live");           // demo: preview pass on
  await ctx.close();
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
test("phone width: no horizontal page scroll, gate and CTA visible", { skip }, async () => {
  const { page, ctx } = await open("", { w: 390 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), true);
  assert.ok(await page.locator(".unlock .btn.primary").isVisible());
  await ctx.close();
});
test("legal pages exist and are non-affiliated, non-betting", { skip }, async () => {
  for (const p of ["terms", "privacy", "refunds", "disclaimer"]) assert.ok(existsSync(join(WEB, "legal", `${p}.html`)));
  assert.match(readFileSync(join(WEB, "legal/disclaimer.html"), "utf8"), /not affiliated with/i);
});

test("live mode, signed out: Supabase is never asked for gated snapshots", { skip }, async () => {
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 } });
  await ctx.route("**/config.js", r => r.fulfill({ contentType: "text/javascript", body:
    `export const CONFIG = { mode: "live", dataBase: "data/example", supabaseUrl: "https://x.supabase.co", supabaseAnonKey: "anon", razorpayKeyId: "rzp_test", apiBase: "", replayUrl: "#" };` }));
  await ctx.route("https://cdn.jsdelivr.net/**", r => r.fulfill({ contentType: "text/javascript", body: `
    const base = ${JSON.stringify(base)};
    const j = async p => (await fetch(base + "data/example/" + p)).json();
    export function createClient() {
      window.__tables = [];
      const mk = table => { const q = { table, f: {} };
        const b = { select() { return b; }, order() { return b; },
          eq(k, v) { q.f[k] = v; return b; },
          async single() { return b.run(true); }, async maybeSingle() { return b.run(true); },
          then(ok, no) { return b.run(false).then(ok, no); },
          async run(one) { window.__tables.push(table);
            if (table === "gps") { const i = await j("index.json"); return { data: i.gps.map(g => ({ id: g.gp_id, season: g.season, round: g.round, name: g.name, race_start: g.race_date + "T13:00:00Z" })) }; }
            if (table === "products") return { data: [{ id: "weekend", kind: "weekend", title: "Weekend Pass", price_paise: 9900 }, { id: "season-2026", kind: "season", season: 2026, title: "Season Pass", price_paise: 79900 }] };
            if (table === "snapshot_free") {
              if (q.f.session === "race" && !q.f.gp_id) return { data: [{ payload: (await j("scorecards.json")).scorecards[0] }] };
              if (q.f.gp_id) return { data: { payload: await j(q.f.gp_id + "/" + q.f.session + ".free.json") } };
              const i = await j("index.json"); return { data: i.gps.flatMap(g => g.sessions.map(s => ({ gp_id: g.gp_id, session: s }))) }; }
            return { data: null }; } };
        return b; };
      return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange() {}, signInWithOAuth: async () => ({}) }, from: mk };
    }` }));
  const page = await ctx.newPage();
  const reqs = [];
  page.on("request", r => reqs.push(r.url()));
  await page.goto(base);
  await page.waitForSelector(".hero");
  assert.ok(await page.locator(".unlock").isVisible());
  assert.match(await page.locator(".bar").first().innerText(), /Sign in with Google/i);
  const tables = await page.evaluate(() => window.__tables);
  assert.ok(tables.includes("snapshot_free"));
  assert.ok(!tables.includes("snapshot_paid"), "signed-out viewer queried the gated table");
  assert.equal(reqs.filter(u => u.includes(".paid.json")).length, 0);
  await ctx.close();
});
