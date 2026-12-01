import { test } from "node:test";
import assert from "node:assert/strict";
import { hmacHex } from "../functions/_lib/razorpay.ts";
import { handleWebhook, type Deps } from "../functions/_lib/webhook.ts";
import { createOrder, type OrderDeps } from "../functions/_lib/order.ts";

const SECRET = "whsec_test";
function deps(log: string[]): Deps {
  return { secret: SECRET,
    fulfil: async (e, o, p) => { log.push(`fulfil ${e} ${o} ${p}`); return "fulfilled"; },
    revoke: async (e, p) => { log.push(`revoke ${e} ${p}`); return "revoked"; },
    markFailed: async o => { log.push(`failed ${o}`); } };
}
const paid = JSON.stringify({ event: "order.paid", payload: { order: { entity: { id: "order_1" } }, payment: { entity: { id: "pay_1", order_id: "order_1" } } } });

test("valid signature fulfils", async () => {
  const log: string[] = [];
  const r = await handleWebhook(paid, { signature: await hmacHex(SECRET, paid), eventId: "ev1" }, deps(log));
  assert.equal(r.status, 200); assert.deepEqual(log, ["fulfil ev1 order_1 pay_1"]);
});
test("bad, missing or tampered signature never touches the database", async () => {
  const log: string[] = [];
  for (const sig of ["deadbeef", null, await hmacHex(SECRET, paid + " ")]) {
    assert.equal((await handleWebhook(paid, { signature: sig, eventId: "ev" }, deps(log))).status, 401);
  }
  assert.equal((await handleWebhook(paid, { signature: await hmacHex("other", paid), eventId: "ev" }, deps(log))).status, 401);
  assert.deepEqual(log, []);
});
test("empty secret fails closed", async () => {
  const d = deps([]); d.secret = "";
  assert.equal((await handleWebhook(paid, { signature: "00", eventId: "ev" }, d)).status, 401);
});
test("refund revokes; other events are acknowledged and ignored; failed is noted", async () => {
  const log: string[] = [];
  const send = async (b: object) => { const s = JSON.stringify(b);
    return handleWebhook(s, { signature: await hmacHex(SECRET, s), eventId: "e" }, deps(log)); };
  await send({ event: "refund.processed", payload: { refund: { entity: { payment_id: "pay_1" } } } });
  await send({ event: "payment.captured", payload: {} });
  await send({ event: "payment.failed", payload: { payment: { entity: { id: "p", order_id: "order_2" } } } });
  assert.deepEqual(log, ["revoke e pay_1", "failed order_2"]);
});
test("missing event id is rejected", async () => {
  assert.equal((await handleWebhook(paid, { signature: await hmacHex(SECRET, paid), eventId: null }, deps([]))).status, 400);
});

function od(over: Partial<OrderDeps> = {}): OrderDeps & { saved: any[] } {
  const saved: any[] = [];
  return { saved, userId: "u1",
    product: async id => id === "weekend" ? { id, kind: "weekend", season: null, price_paise: 9900, active: true }
                      : id === "off" ? { id, kind: "weekend", season: null, price_paise: 1, active: false } : null,
    gpExists: async id => id === "2026-22", alreadyOwns: async () => false,
    createRazorpayOrder: async () => ({ id: "order_x" }), saveOrder: async r => { saved.push(r); }, ...over } as any;
}
test("order price comes from the database, ignoring anything the client sends", async () => {
  const d = od();
  const r = await createOrder({ product: "weekend", gp: "2026-22", amount: 1 } as any, d);
  assert.equal(r.status, 200); assert.equal(d.saved[0].amount_paise, 9900);
});
test("order guards: auth, product, race, duplicate", async () => {
  assert.equal((await createOrder({ product: "weekend", gp: "2026-22" }, od({ userId: null }))).status, 401);
  assert.equal((await createOrder({ product: "nope" }, od())).status, 400);
  assert.equal((await createOrder({ product: "off", gp: "2026-22" }, od())).status, 400);
  assert.equal((await createOrder({ product: "weekend", gp: "1999-01" }, od())).status, 400);
  assert.equal((await createOrder({ product: "weekend", gp: "2026-22" }, od({ alreadyOwns: async () => true }))).status, 409);
});
