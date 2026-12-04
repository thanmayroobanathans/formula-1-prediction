// Cloudflare Worker entry: serves the static site (web/) and the two payment endpoints.
// Same handlers as functions/api/*, wired by path. Secrets are Worker variables (never in the repo).
import { onRequestPost as createOrder } from "../functions/api/create-order.ts";
import { onRequestPost as razorpayWebhook } from "../functions/api/razorpay-webhook.ts";

type Env = Record<string, string> & { ASSETS: { fetch(req: Request): Promise<Response> } };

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
      return handler({ request, env });
    }
    if (pathname.startsWith("/api/")) return new Response("Not found", { status: 404 });
    return env.ASSETS.fetch(request);
  },
};
