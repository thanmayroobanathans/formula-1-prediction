// Cloudflare Pages Function: POST /api/razorpay-webhook
// Env: RAZORPAY_WEBHOOK_SECRET, SUPABASE_URL, SUPABASE_SERVICE_KEY (secrets, never in the repo).
import { handleWebhook } from "../_lib/webhook.ts";

export const onRequestPost = async ({ request, env }: { request: Request; env: Record<string, string> }) => {
  const rpc = async (fn: string, args: object) => {
    const r = await fetch(`${env.SUPABASE_URL}/rest/v1/rpc/${fn}`, {
      method: "POST",
      headers: { apikey: env.SUPABASE_SERVICE_KEY, authorization: `Bearer ${env.SUPABASE_SERVICE_KEY}`, "content-type": "application/json" },
      body: JSON.stringify(args),
    });
    if (!r.ok) throw new Error(`rpc ${fn} ${r.status}`);   // 5xx makes Razorpay retry: correct
    return r.json();
  };
  const raw = await request.text();                         // raw bytes: the signature covers them
  const reply = await handleWebhook(raw,
    { signature: request.headers.get("x-razorpay-signature"), eventId: request.headers.get("x-razorpay-event-id") },
    {
      secret: env.RAZORPAY_WEBHOOK_SECRET,
      fulfil: (e, o, p) => rpc("fulfil_order", { p_event: e, p_rzp_order: o, p_payment: p }),
      revoke: (e, p) => rpc("revoke_by_payment", { p_event: e, p_payment: p }),
      markFailed: async (o) => {
        await fetch(`${env.SUPABASE_URL}/rest/v1/orders?razorpay_order_id=eq.${encodeURIComponent(o)}&status=eq.created`, {
          method: "PATCH",
          headers: { apikey: env.SUPABASE_SERVICE_KEY, authorization: `Bearer ${env.SUPABASE_SERVICE_KEY}`, "content-type": "application/json" },
          body: JSON.stringify({ status: "failed" }),
        });
      },
    });
  return new Response(reply.body, { status: reply.status });
};
