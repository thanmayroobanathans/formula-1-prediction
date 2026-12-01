// Row-level-security rules, run against a real Postgres (PGlite, WASM).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { PGlite } from "@electric-sql/pglite";

const MIGRATION = readFileSync(new URL("../supabase/migrations/0001_init.sql", import.meta.url), "utf8");
const U1 = "00000000-0000-0000-0000-000000000001";
const U2 = "00000000-0000-0000-0000-000000000002";

async function boot() {
  const db = new PGlite();
  // Minimal stand-ins for what Supabase provides.
  await db.exec(`
    create schema auth;
    create function auth.uid() returns uuid language sql stable as
      $$ select nullif(current_setting('app.uid', true), '')::uuid $$;
    create role authenticated; create role anon;
    grant usage on schema public, auth to authenticated, anon;
  `);
  await db.exec(MIGRATION);
  await db.exec(`grant select on all tables in schema public to authenticated, anon;`);
  await db.exec(`
    insert into gps values ('2026-22', 2026, 22, 'Qatar', now() + interval '3 days'),
                           ('2026-21', 2026, 21, 'Vegas', now() - interval '5 days'),
                           ('2027-01', 2027, 1,  'Next',  now() + interval '30 days');
    insert into snapshot_free values ('2026-22','pre','{"k":"free"}');
    insert into snapshot_paid values ('2026-22','pre','{"k":"paid22"}'),
                                     ('2026-21','pre','{"k":"paid21"}'),
                                     ('2027-01','pre','{"k":"paid27"}');
  `);
  return db;
}
async function as(db, uid, sql) {
  await db.exec(`set role ${uid ? "authenticated" : "anon"}; select set_config('app.uid','${uid ?? ""}',false);`);
  try { return (await db.query(sql)).rows; } finally { await db.exec("reset role;"); }
}
async function buy(db, uid, product, gp, rzp, event, pay = "pay_" + rzp) {
  await db.query(`insert into orders (user_id, product_id, gp_id, amount_paise, razorpay_order_id)
                  values ($1,$2,$3,1,$4)`, [uid, product, gp, rzp]);
  return (await db.query(`select fulfil_order($1,$2,$3) r`, [event, rzp, pay])).rows[0].r;
}

test("free snapshots are public; paid ones are not", async () => {
  const db = await boot();
  assert.equal((await as(db, null, "select * from snapshot_free")).length, 1);
  const paid = await as(db, U1, "select gp_id from snapshot_paid order by gp_id");
  assert.deepEqual(paid.map(r => r.gp_id), ["2026-21"]);   // only the revealed (past) race
  assert.equal((await as(db, null, "select * from snapshot_paid where gp_id='2026-22'")).length, 0);
});

test("a weekend pass opens exactly one GP", async () => {
  const db = await boot();
  assert.equal(await buy(db, U1, "weekend", "2026-22", "o1", "e1"), "fulfilled");
  const mine = await as(db, U1, "select gp_id from snapshot_paid order by gp_id");
  assert.deepEqual(mine.map(r => r.gp_id), ["2026-21", "2026-22"]);
  const other = await as(db, U2, "select gp_id from snapshot_paid where gp_id='2026-22'");
  assert.equal(other.length, 0);
});

test("a season pass opens its season only", async () => {
  const db = await boot();
  await buy(db, U1, "season-2026", null, "o2", "e2");
  const gps = (await as(db, U1, "select gp_id from snapshot_paid order by gp_id")).map(r => r.gp_id);
  assert.deepEqual(gps, ["2026-21", "2026-22"]);   // 2027 stays closed
});

test("webhook replay and duplicate payment do not double-grant", async () => {
  const db = await boot();
  assert.equal(await buy(db, U1, "weekend", "2026-22", "o3", "e3"), "fulfilled");
  assert.equal((await db.query(`select fulfil_order('e3','o3','pay_o3') r`)).rows[0].r, "duplicate");
  assert.equal((await db.query(`select fulfil_order('e3b','o3','pay_o3') r`)).rows[0].r, "already_paid");
  assert.equal((await db.query(`select count(*)::int n from entitlements`)).rows[0].n, 1);
});

test("unknown order is refused, refund revokes access", async () => {
  const db = await boot();
  assert.equal((await db.query(`select fulfil_order('e9','nope','p') r`)).rows[0].r, "unknown_order");
  await buy(db, U1, "weekend", "2026-22", "o4", "e4");
  assert.equal((await db.query(`select revoke_by_payment('r4','pay_o4') r`)).rows[0].r, "revoked");
  assert.equal((await as(db, U1, "select * from snapshot_paid where gp_id='2026-22'")).length, 0);
});

test("clients cannot write money tables or call fulfilment", async () => {
  const db = await boot();
  await db.exec("grant insert, update on orders, entitlements to authenticated;");  // even if mis-granted
  await db.exec("set role authenticated; select set_config('app.uid','" + U1 + "',false);");
  await assert.rejects(db.query(`insert into entitlements (user_id, kind, season, order_id)
    values ('${U1}','season',2026, gen_random_uuid())`));
  await db.exec("reset role;");
  await db.exec("set role authenticated;");
  await assert.rejects(db.query(`select fulfil_order('x','y','z')`), /permission denied/);
});

test("users see only their own orders", async () => {
  const db = await boot();
  await buy(db, U1, "weekend", "2026-22", "o5", "e5");
  assert.equal((await as(db, U2, "select * from orders")).length, 0);
  assert.equal((await as(db, U1, "select * from orders")).length, 1);
});
