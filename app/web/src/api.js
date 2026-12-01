// Data access. Two modes, one interface.
//   demo: bundled example files; the "pass" is a local toggle, so the whole funnel can be tried
//         with no backend and no money.
//   live: Supabase (Google sign-in; row-level security decides what a user may read) and
//         Razorpay via our two Pages Functions. Prices come from the database, never from here.
// Gated snapshots are requested ONLY when the viewer is entitled (demo: preview toggle on;
// live: RLS returns the row). A free viewer's browser never downloads the 20-driver matrix.
import { CONFIG } from "../config.js";

const j = async (url, init) => {
  const r = await fetch(url, init);
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  return r.json();
};

let sb = null, session = null, preview = false;

async function client() {
  if (sb) return sb;
  const { createClient } = await import("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/+esm");
  sb = createClient(CONFIG.supabaseUrl, CONFIG.supabaseAnonKey);
  const { data } = await sb.auth.getSession();
  session = data.session;
  sb.auth.onAuthStateChange((_e, s) => { session = s; document.dispatchEvent(new CustomEvent("pw-auth")); });
  return sb;
}

export const live = () => CONFIG.mode === "live";
export const signedIn = () => (live() ? !!session : false);
export const userEmail = () => session?.user?.email ?? null;
export const previewOn = () => preview;
export function setPreview(on) { preview = on; }
export async function init() { if (live()) await client(); }

export async function loadIndex() {
  if (!live()) return j(`${CONFIG.dataBase}/index.json`);
  const s = await client();
  const { data, error } = await s.from("gps").select("*").order("season").order("round");
  if (error) throw error;
  const rows = (await s.from("snapshot_free").select("gp_id,session")).data ?? [];
  const by = {};
  for (const r of rows) (by[r.gp_id] ??= []).push(r.session);
  const order = ["pre", "practice", "quali", "race"];
  return { gps: data.map(g => ({ gp_id: g.id, season: g.season, round: g.round, name: g.name,
    race_date: g.race_start?.slice(0, 10), race_start: g.race_start, sessions: order.filter(x => (by[g.id] ?? []).includes(x)) })) };
}

export async function loadFree(gp, stage) {
  if (!live()) return j(`${CONFIG.dataBase}/${gp}/${stage}.free.json`);
  const s = await client();
  const { data, error } = await s.from("snapshot_free").select("payload").eq("gp_id", gp).eq("session", stage).single();
  if (error) throw error;
  return data.payload;
}

/** The full payload, or null when the viewer has no access. Never throws for "locked". */
export async function loadFull(gp, stage) {
  if (!live()) return preview ? j(`${CONFIG.dataBase}/${gp}/${stage}.paid.json`) : null;
  if (!session) return null;                       // not signed in: do not even ask
  const s = await client();
  const { data } = await s.from("snapshot_paid").select("payload").eq("gp_id", gp).eq("session", stage).maybeSingle();
  return data?.payload ?? null;
}

export async function loadScorecards() {
  if (!live()) return (await j(`${CONFIG.dataBase}/scorecards.json`)).scorecards;
  const s = await client();
  return ((await s.from("snapshot_free").select("payload").eq("session", "race")).data ?? []).map(r => r.payload);
}

export async function signInGoogle() {
  if (!live()) { preview = true; return "demo"; }
  const s = await client();
  const { error } = await s.auth.signInWithOAuth({ provider: "google", options: { redirectTo: location.origin + location.pathname } });
  if (error) throw error;
  return "redirect";
}
export async function signOut() { if (live()) { const s = await client(); await s.auth.signOut(); } preview = false; }

export async function loadProducts() {
  if (!live()) return [
    { id: "weekend", kind: "weekend", title: "Weekend Pass", price_paise: 9900 },
    { id: "season-2026", kind: "season", title: "Season Pass", price_paise: 79900 }];
  const s = await client();
  return (await s.from("products").select("*").eq("active", true).order("price_paise")).data ?? [];
}

/** Razorpay Checkout. The server chooses the price; access arrives via the signed webhook. */
export async function buy(productId, gp) {
  if (!live()) { preview = true; return "demo"; }
  if (!session) throw new Error("Sign in with Google first");
  const r = await fetch(`${CONFIG.apiBase}/api/create-order`, { method: "POST",
    headers: { "content-type": "application/json", authorization: `Bearer ${session.access_token}` },
    body: JSON.stringify({ product: productId, gp }) });
  const order = await r.json();
  if (!r.ok) throw new Error(order.error || "Could not start payment");
  await new Promise((ok, no) => { const sc = document.createElement("script");
    sc.src = "https://checkout.razorpay.com/v1/checkout.js"; sc.onload = ok; sc.onerror = () => no(new Error("Checkout failed to load")); document.head.append(sc); });
  await new Promise((ok, no) => {
    new window.Razorpay({ key: CONFIG.razorpayKeyId, order_id: order.order_id, amount: order.amount, currency: order.currency,
      name: "Pitwall", description: "Independent race-strategy analytics", handler: ok,
      modal: { ondismiss: () => no(new Error("Payment cancelled")) } }).open();
  });
  return "paid";
}
