// Data access. Two modes, one interface.
//   demo: bundled example files; "pass" is a local toggle, so the whole product can be tried offline.
//   live: Supabase (RLS decides what a user may read) + Razorpay via our two Pages Functions.
// Paid snapshots are only ever requested when the viewer is entitled (demo) or via RLS (live):
// a free viewer's browser never downloads the 20-driver matrix.
import { CONFIG } from "../config.js";

const j = async (url, init) => {
  const r = await fetch(url, init);
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  return r.json();
};

let sb = null, session = null, demoPass = false;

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
export const demoHasPass = () => demoPass;
export function setDemoPass(on) { demoPass = on; }

export async function init() { if (live()) await client(); }

export async function loadIndex() {
  if (!live()) return j(`${CONFIG.dataBase}/index.json`);
  const s = await client();
  const { data, error } = await s.from("gps").select("*").order("season").order("round");
  if (error) throw error;
  const sessions = await s.from("snapshot_free").select("gp_id,session");
  const by = {};
  for (const r of sessions.data ?? []) (by[r.gp_id] ??= []).push(r.session);
  const order = ["pre", "practice", "quali", "race"];
  return { gps: data.map(g => ({ gp_id: g.id, season: g.season, round: g.round, name: g.name, race_date: g.race_start?.slice(0, 10),
    sessions: order.filter(x => (by[g.id] ?? []).includes(x)) })) };
}

export async function loadFree(gp, stage) {
  if (!live()) return j(`${CONFIG.dataBase}/${gp}/${stage}.free.json`);
  const s = await client();
  const { data, error } = await s.from("snapshot_free").select("payload").eq("gp_id", gp).eq("session", stage).single();
  if (error) throw error;
  return data.payload;
}

/** Returns the paid payload, or null when the viewer has no access. Never throws for "locked". */
export async function loadPaid(gp, stage) {
  if (!live()) return demoPass ? j(`${CONFIG.dataBase}/${gp}/${stage}.paid.json`) : null;
  const s = await client();
  const { data } = await s.from("snapshot_paid").select("payload").eq("gp_id", gp).eq("session", stage).maybeSingle();
  return data?.payload ?? null;
}

export async function loadScorecards() {
  if (!live()) return (await j(`${CONFIG.dataBase}/scorecards.json`)).scorecards;
  const s = await client();
  const { data } = await s.from("snapshot_free").select("payload").eq("session", "race");
  return (data ?? []).map(r => r.payload);
}

export async function signIn(email) {
  const s = await client();
  const { error } = await s.auth.signInWithOtp({ email, options: { emailRedirectTo: location.href } });
  if (error) throw error;
}
export async function signOut() { const s = await client(); await s.auth.signOut(); }

export async function loadProducts() {
  if (!live()) return [
    { id: "weekend", kind: "weekend", title: "Weekend Pass", price_paise: 9900 },
    { id: "season-2026", kind: "season", title: "Season Pass 2026", price_paise: 79900 }];
  const s = await client();
  const { data } = await s.from("products").select("*").eq("active", true).order("price_paise");
  return data ?? [];
}

/** Starts Razorpay Checkout. The server decides the price; access arrives via the webhook. */
export async function buy(productId, gp) {
  if (!live()) { demoPass = true; return "demo"; }
  if (!session) throw new Error("Sign in first");
  const r = await fetch(`${CONFIG.apiBase}/api/create-order`, { method: "POST",
    headers: { "content-type": "application/json", authorization: `Bearer ${session.access_token}` },
    body: JSON.stringify({ product: productId, gp }) });
  const order = await r.json();
  if (!r.ok) throw new Error(order.error || "Could not start payment");
  await new Promise((ok, no) => { const sc = document.createElement("script");
    sc.src = "https://checkout.razorpay.com/v1/checkout.js"; sc.onload = ok; sc.onerror = () => no(new Error("Checkout failed to load")); document.head.append(sc); });
  await new Promise((ok, no) => {
    const rz = new window.Razorpay({ key: CONFIG.razorpayKeyId, order_id: order.order_id, amount: order.amount,
      currency: order.currency, name: "pitwall passes", handler: ok, modal: { ondismiss: () => no(new Error("Payment cancelled")) } });
    rz.open();
  });
  return "paid";
}
