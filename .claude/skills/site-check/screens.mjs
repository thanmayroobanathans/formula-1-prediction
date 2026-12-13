// Usage: node screens.mjs <url> <outdir>. Screenshots + console errors at desktop and phone size.
import { createRequire } from "node:module";
import { mkdirSync } from "node:fs";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const [url, out] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch();
let failed = false;
for (const [w, h] of [[1440, 900], [390, 844]]) {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  const problems = [];
  page.on("console", (m) => m.type() === "error" && problems.push(`console: ${m.text()}`));
  page.on("pageerror", (e) => problems.push(`pageerror: ${e.message}`));
  page.on("requestfailed", (r) => problems.push(`failed: ${r.url()}`));
  await page.goto(url, { waitUntil: "networkidle" });
  await page.mouse.move(w / 2, h / 2);
  await page.waitForTimeout(4000);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
  if (overflow) problems.push("horizontal overflow");
  await page.screenshot({ path: `${out}/site-${w}x${h}.png` });
  console.log(`${w}x${h}: ${problems.length ? problems.join(" | ") : "ok"}`);
  failed ||= problems.length > 0;
  await page.close();
}
await browser.close();
process.exit(failed ? 1 : 0);
