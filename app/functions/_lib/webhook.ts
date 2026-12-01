// Pure webhook logic: the endpoint injects the database, so this is testable without network.
import { verifySignature } from "./razorpay.ts";

export interface Deps {
  secret: string;
  fulfil(eventId: string, rzpOrderId: string, paymentId: string): Promise<string>;
  revoke(eventId: string, paymentId: string): Promise<string>;
  markFailed(rzpOrderId: string): Promise<void>;
}
export interface Reply { status: number; body: string }

export async function handleWebhook(rawBody: string, headers: { signature: string | null; eventId: string | null },
                                    deps: Deps): Promise<Reply> {
  if (!(await verifySignature(deps.secret, rawBody, headers.signature))) return { status: 401, body: "bad signature" };
  if (!headers.eventId) return { status: 400, body: "missing event id" };
  let ev: any;
  try { ev = JSON.parse(rawBody); } catch { return { status: 400, body: "bad json" }; }
  const pay = ev?.payload?.payment?.entity;
  const ord = ev?.payload?.order?.entity;
  switch (ev?.event) {
    case "order.paid": {                       // the source of truth for a completed payment
      const orderId = ord?.id ?? pay?.order_id;
      if (!orderId || !pay?.id) return { status: 400, body: "missing ids" };
      return { status: 200, body: await deps.fulfil(headers.eventId, orderId, pay.id) };
    }
    case "payment.failed":
      if (pay?.order_id) await deps.markFailed(pay.order_id);
      return { status: 200, body: "noted" };
    case "refund.processed": {
      const paymentId = ev?.payload?.refund?.entity?.payment_id ?? pay?.id;
      if (!paymentId) return { status: 400, body: "missing payment" };
      return { status: 200, body: await deps.revoke(headers.eventId, paymentId) };
    }
    default:                                   // payment.captured etc: acknowledge, do nothing
      return { status: 200, body: "ignored" };
  }
}
