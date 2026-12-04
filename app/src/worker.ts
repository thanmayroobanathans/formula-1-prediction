// Cloudflare Worker entry: serves the static site (web/) and the two payment endpoints.
// Same handlers as functions/api/*, wired by path. Secrets are Worker variables (never in the repo).
import { onRequestPost as createOrder } from "../functions/api/create-order.ts";
import { onRequestPost as razorpayWebhook } from "../functions/api/razorpay-webhook.ts";

type Env = Record<string, string> & { ASSETS: { fetch(req: Request): Promise<Response> } };

const REQUIRED: Record<string, string[]> = {
  "/api/create-order": ["SUPABASE_URL", "SUPABASE_SERVICE_KEY", "RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET"],
  "/api/razorpay-webhook": ["SUPABASE_URL", "SUPABASE_SERVICE_KEY", "RAZORPAY_WEBHOOK_SECRET"],
};
const json = (status: number, body: object) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const { pathname } = new URL(request.url);
    const routes: Record<string, typeof createOrder> = {
      "/api/create-order": createOrder,
      "/api/razorpay-webhook": razorpayWebhook,
    };
    const handler = routes[pathname];
    if (handler) {
      if (request.method !== "POST") return new Response("Method not allowed", { status: 405, headers: { allow: "POST" } });
      const need = REQUIRED[pathname] ?? [];
      const missing = need.filter(k => !env[k] || /[^\x20-\x7e]/.test(env[k]));   // absent, empty or with stray characters
      if (missing.length) return json(500, { error: `Server not configured: fix variable(s) ${missing.join(", ")}` });
      try {
        return await handler({ request, env });
      } catch (e) {                                  // never leak an HTML crash page to the app
        console.error(pathname, e);
        return json(500, { error: `Server error: ${e instanceof Error ? e.message : "unknown"}` });
      }
    }
    if (pathname.startsWith("/api/")) return new Response("Not found", { status: 404 });
    return env.ASSETS.fetch(request);
  },
};
