// Cloudflare Pages Function: POST /api/create-order  {product, gp?}  (Authorization: Bearer <supabase jwt>)
// Env: SUPABASE_URL, SUPABASE_SERVICE_KEY, RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET.
import { createOrder } from "../_lib/order.ts";

export const onRequestPost = async ({ request, env }: { request: Request; env: Record<string, string> }) => {
  const sb = (path: string, init: RequestInit = {}) => fetch(`${env.SUPABASE_URL}/rest/v1/${path}`, {
    ...init, headers: { apikey: env.SUPABASE_SERVICE_KEY, authorization: `Bearer ${env.SUPABASE_SERVICE_KEY}`,
                        "content-type": "application/json", ...(init.headers ?? {}) } });
  const who = await fetch(`${env.SUPABASE_URL}/auth/v1/user`, {
    headers: { apikey: env.SUPABASE_SERVICE_KEY, authorization: request.headers.get("authorization") ?? "" } });
  const userId = who.ok ? ((await who.json()) as { id: string }).id : null;
  const input = await request.json().catch(() => ({})) as { product?: string; gp?: string };
  const out = await createOrder(input, {
    userId,
    product: async id => (await (await sb(`products?id=eq.${encodeURIComponent(id)}&select=*`)).json() as any[])[0] ?? null,
    gpExists: async id => ((await (await sb(`gps?id=eq.${encodeURIComponent(id)}&select=id`)).json()) as any[]).length > 0,
    alreadyOwns: async (u, p, gp) => {
      const q = p.kind === "weekend" ? `gp_id=eq.${gp}` : `season=eq.${p.season}`;
      return ((await (await sb(`entitlements?user_id=eq.${u}&revoked_at=is.null&kind=eq.${p.kind}&${q}&select=id`)).json()) as any[]).length > 0;
    },
    createRazorpayOrder: async (amount, receipt) => {
      const r = await fetch("https://api.razorpay.com/v1/orders", { method: "POST",
        headers: { authorization: "Basic " + btoa(`${env.RAZORPAY_KEY_ID}:${env.RAZORPAY_KEY_SECRET}`), "content-type": "application/json" },
        body: JSON.stringify({ amount, currency: "INR", receipt }) });
      if (!r.ok) throw new Error("razorpay " + r.status);
      return r.json() as Promise<{ id: string }>;
    },
    saveOrder: async row => { await sb("orders", { method: "POST", body: JSON.stringify(row) }); },
  });
  return new Response(JSON.stringify(out.body), { status: out.status, headers: { "content-type": "application/json" } });
};
