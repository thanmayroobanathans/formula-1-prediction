import { test } from "node:test";
import assert from "node:assert/strict";
import worker from "../src/worker.ts";

const ASSETS = { fetch: async () => new Response("static") };
const call = (path, env, method = "POST") =>
  worker.fetch(new Request("https://x.test" + path, { method, body: method === "POST" ? "{}" : undefined }), { ASSETS, ...env });

test("missing variables give a JSON error naming them, never a crash page", async () => {
  const r = await call("/api/create-order", {});
  assert.equal(r.status, 500);
  const b = await r.json();
  assert.match(b.error, /SUPABASE_URL/);
  assert.match(b.error, /RAZORPAY_KEY_SECRET/);
});

test("a variable with stray characters is reported", async () => {
  const r = await call("/api/create-order", { SUPABASE_URL: "https://a.supabase.co", SUPABASE_SERVICE_KEY: "abc\n", RAZORPAY_KEY_ID: "k", RAZORPAY_KEY_SECRET: "s" });
  assert.match((await r.json()).error, /SUPABASE_SERVICE_KEY/);
});

test("an exception inside a handler becomes JSON", async () => {
  const env = { SUPABASE_URL: "not a url", SUPABASE_SERVICE_KEY: "k", RAZORPAY_KEY_ID: "k", RAZORPAY_KEY_SECRET: "s" };
  const r = await call("/api/create-order", env);
  assert.equal(r.status, 500);
  assert.match(r.headers.get("content-type"), /json/);
});

test("GET on an api route is 405 and other paths are static", async () => {
  assert.equal((await call("/api/create-order", {}, "GET")).status, 405);
  assert.equal(await (await call("/", {}, "GET")).text(), "static");
});
