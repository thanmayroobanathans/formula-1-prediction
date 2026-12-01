import * as api from "./api.js";
import { scenario } from "./whatif.js";
import { CONFIG } from "../config.js";

const $ = (s, r = document) => r.querySelector(s);
const pct = (x, d = 1) => (x * 100).toFixed(d) + "%";
const pts = x => (x >= 0 ? "+" : "−") + Math.abs(x * 100).toFixed(1);
const inr = p => "₹" + (p / 100).toFixed(0);

function h(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs ?? {})) {
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v === true) e.setAttribute(k, "");
    else if (v !== false && v != null) e.setAttribute(k, v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) e.append(kid.nodeType ? kid : document.createTextNode(kid));
  return e;
}
const toast = msg => { const t = h("div", { class: "toast", role: "status" }, msg); document.body.append(t); setTimeout(() => t.remove(), 4000); };

const S = { index: null, gp: null, stage: null, free: null, paid: null, scorecards: [], products: [], route: "home",
            whatif: { rain_pct: null, sc_pct: null, penalties: {} }, timer: null };

// ---------- theme: dark pitwall by default, parchment optional ----------
function theme() { let t = null; try { t = localStorage.getItem("pw-theme"); } catch { /* blocked */ } if (t) document.documentElement.dataset.theme = t; }
function toggleTheme() {
  const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("pw-theme", next); } catch { /* ignore */ }
}

// ---------- data ----------
async function pick(gp, stage) {
  S.gp = gp; S.stage = stage;
  const sessions = S.index.gps.find(g => g.gp_id === gp).sessions;
  if (!sessions.includes(stage)) S.stage = sessions.filter(s => s !== "race").at(-1) ?? sessions[0];
  S.free = await api.loadFree(S.gp, S.stage);
  S.paid = S.stage === "race" ? null : await api.loadFull(S.gp, S.stage);
  S.whatif = { rain_pct: S.paid?.whatif.neutral.rain_pct ?? null, sc_pct: S.paid?.whatif.neutral.sc_pct ?? null, penalties: {} };
  render();
}
const route = () => (location.hash.replace(/^#\/?/, "") || "home").split("?")[0];

// ---------- chrome ----------
function topbar() {
  const gps = S.index.gps;
  const link = (r, label) => h("a", { href: r === "home" ? "#/" : `#/${r}`, "aria-current": S.route === r ? "page" : null }, label);
  return h("div", { class: "bar" }, h("div", { class: "wrap" },
    h("a", { class: "brand", href: "#/" }, "pit", h("b", {}, "wall")),
    h("nav", { class: "nav", "aria-label": "Main" }, link("home", "Pitwall"), link("lab", "Strategy lab"), link("receipts", "The receipts"),
      h("a", { href: CONFIG.replayUrl }, "Race replay ↗")),
    h("span", { class: "grow" }),
    h("label", { class: "sr", for: "gp" }, "Grand Prix"),
    h("select", { id: "gp", onchange: e => pick(e.target.value, S.stage) },
      gps.map(g => h("option", { value: g.gp_id, selected: g.gp_id === S.gp }, `${g.season} R${g.round} · ${g.name}`))),
    S.paid ? h("span", { class: "badge live" }, "PASS ACTIVE") : h("button", { class: "badge", onclick: openCheckout }, "UNLOCK"),
    api.live()
      ? (api.signedIn() ? h("button", { onclick: () => api.signOut() }, "Sign out") : h("button", { onclick: googleIn }, "Sign in with Google"))
      : h("button", { onclick: () => togglePreview(!S.paid) }, S.paid ? "Preview: on" : "Preview: off"),
    h("button", { onclick: toggleTheme, "aria-label": "Toggle dark and parchment theme" }, "◐")));
}
async function togglePreview(on) { api.setPreview(on); await pick(S.gp, S.stage); }
async function googleIn() { try { await api.signInGoogle(); } catch (e) { toast(e.message); } }

function footer() {
  return h("footer", { class: "site" }, h("div", { class: "wrap" },
    h("div", { class: "foot-links" }, ["terms", "privacy", "refunds", "disclaimer"].map(p =>
      h("a", { href: `legal/${p}.html` }, { terms: "Terms", privacy: "Privacy", refunds: "Refund policy", disclaimer: "Non-affiliation" }[p]))),
    "Independent motorsport race-strategy analytics. Forecasts are statistical, not guarantees. Not affiliated with, endorsed by or connected to Formula 1, the FIA or any team. Open-source engine: ",
    h("a", { href: "https://github.com/thanmayroobanathans/formula-1-prediction" }, "pitwall-f1"), "."));
}

// ---------- home ----------
function countdown(dateStr) {
  const target = Date.parse(dateStr + "T13:00:00Z");     // race-day estimate: date only is published
  const box = h("div", { class: "countdown", role: "timer", "aria-label": "Time to race day" });
  const tick = () => {
    const ms = target - Date.now();
    if (ms <= 0) { box.replaceChildren(h("div", {}, h("b", {}, "FINAL"), h("span", {}, "RACE RUN"))); return; }
    const d = Math.floor(ms / 864e5), hh = Math.floor(ms / 36e5) % 24, m = Math.floor(ms / 6e4) % 60, s = Math.floor(ms / 1e3) % 60;
    box.replaceChildren(...[[d, "DAYS"], [hh, "HRS"], [m, "MIN"], [s, "SEC"]].map(([v, l]) => h("div", {}, h("b", {}, String(v).padStart(2, "0")), h("span", {}, l))));
  };
  tick(); clearInterval(S.timer); S.timer = setInterval(tick, 1000);
  return box;
}

function stageTabs() {
  const g = S.index.gps.find(x => x.gp_id === S.gp);
  const labels = { pre: "PRE-WEEKEND", practice: "POST-PRACTICE", quali: "POST-QUALI", race: "SCORECARD" };
  return h("div", { class: "stages", role: "group", "aria-label": "Forecast session" },
    ["pre", "practice", "quali", "race"].map(s => h("button", {
      "aria-pressed": String(S.stage === s), disabled: !g.sessions.includes(s), onclick: () => pick(S.gp, s) }, labels[s])));
}

function hero() {
  const f = S.free, g = f.gp, top = f.top3 ?? [];
  const max = Math.max(...top.map(t => t.win), 0.01);
  const over = Date.parse(g.race_date + "T13:00:00Z") < Date.now();
  const board = h("div", { class: "board", id: "hero" },
    h("header", {}, h("div", {}, h("div", { class: "kicker" }, over ? "LATEST GRAND PRIX · LIVE PITWALL MODEL" : "NEXT GRAND PRIX · LIVE PITWALL MODEL"),
      h("h2", {}, g.name)),
      h("span", { class: "pill now" }, f.status), h("span", { class: "grow" }), countdown(g.race_date)),
    stageTabs());
  if (S.stage !== "race") {
    board.append(h("div", { class: "podium" }, top.map(t => h("div", {},
      h("div", { class: "rank mono" }, `P${t.rank} · WIN CHANCE`), h("div", { class: "code" }, t.code),
      h("div", { class: "team" }, `${t.name} · ${t.team}`), h("div", { class: "pct num" }, pct(t.win)),
      h("div", { class: "winbar", "aria-hidden": "true" }, h("i", { style: `width:${(t.win / max) * 100}%` }))))));
  }
  return board;
}

function briefing() {
  const f = S.free, items = S.paid?.takeaways, n = f.locked?.briefing_items ?? 0;
  const box = h("section", { class: "briefing", id: "briefing" }, h("h3", {}, "Pitwall briefing", h("span", {}, S.paid ? "FULL BRIEF" : "1 OF " + Math.max(n, 1) + " LINES FREE")));
  const ul = h("ul");
  const line = (tag, text, cls = "") => h("li", { class: cls }, h("span", { class: "tag" }, tag), h("span", {}, text));
  if (S.paid) {
    for (const t of items) { const [tag, ...rest] = t.text.split(": "); ul.append(line(tag, rest.join(": "))); }
    for (const m of S.paid.coverage.missing) ul.append(line(m.replaceAll("_", " ").toUpperCase(), "Not yet measured. Shown here so you know what the briefing does not cover.", "nm"));
  } else {
    if (f.teaser) { const [tag, ...rest] = f.teaser.text.split(": "); ul.append(line(tag, rest.join(": "))); }
    for (let i = 1; i < Math.max(n, 3); i++) ul.append(h("li", { class: "locked" }, h("span", { class: "tag" }, "LOCKED"), h("span", { class: "blurtext", "aria-hidden": "true" }, "▒▒▒▒▒ ▒▒▒▒▒▒▒▒ ▒▒▒▒ ▒▒▒▒▒▒▒▒▒ ▒▒▒▒▒▒")));
  }
  box.append(ul);
  return box;
}

function matrix() {
  const f = S.free, locked = !S.paid;
  const sec = h("section", { class: "sec", id: "matrix" }, h("h3", {}, "Driver probability telemetry",
    h("small", {}, locked ? "top 3 free · full 20-driver grid in a pass" : "win · podium · points · DNF, all drivers")));
  const wrap = h("div", { class: "tablewrap" });
  const head = ["Pos", "Drv", "Win", "Podium", "Points", "DNF", "Exp pos", "Δ prev", "Pre→FP2→Q"];
  const table = h("table", {}, h("thead", {}, h("tr", {}, head.map(x => h("th", { scope: "col" }, x)))), h("tbody"));
  const body = table.querySelector("tbody");
  if (locked) {
    for (const r of f.top3) body.append(h("tr", {}, h("td", {}, `P${r.rank}`), h("td", { class: "drv" }, h("b", {}, r.code), h("span", {}, r.team)),
      h("td", { class: "win" }, h("span", {}, pct(r.win))), h("td", { colspan: 6, class: "note" }, "")));
    wrap.append(table);
    const hidden = Math.min(f.locked?.hidden_drivers ?? 17, 9);
    const widths = [78, 61, 52, 47, 39, 33, 29, 24, 22, 19, 16, 14, 12, 11, 9, 8, 7];
    const ghost = h("div", { class: "ghost", "aria-hidden": "true" }, Array.from({ length: hidden }, (_, i) =>
      h("div", {}, h("span", {}, `P${i + 4}`), h("i"), h("i", { class: "w", style: `width:${widths[i % widths.length]}%` }), h("i"))));
    const price = k => inr(S.products.find(p => p.kind === k)?.price_paise ?? 0);
    const gate = h("div", { class: "gate" }, ghost, h("div", { class: "unlock" }, h("div", { class: "card" },
      h("div", { class: "kicker" }, "P4–P20 LOCKED"),
      h("h3", {}, "Unlock the full 20-driver grid and strategy brief"),
      h("p", { class: "note" }, "Every driver's win, podium, points and retirement odds, the full pitwall briefing and the strategy lab."),
      h("div", { class: "row" },
        h("button", { class: "btn primary big", onclick: () => openCheckout("weekend") }, `${price("weekend")} Weekend Pass`),
        h("button", { class: "btn big", onclick: () => openCheckout("season") }, `${price("season")} Season Pass`)))));
    sec.append(wrap, gate);
    return sec;
  }
  const rows = scenario(S.paid.drivers, S.paid.whatif, S.whatif).map(r => ({ ...r, meta: S.paid.drivers.find(d => d.code === r.code) }));
  rows.sort((a, b) => b.win - a.win).forEach((r, i) => {
    const m = r.meta, changed = Math.abs(r.win - m.win) > 0.0005;
    body.append(h("tr", { class: changed ? "changed" : "" }, h("td", {}, String(i + 1)),
      h("td", { class: "drv" }, h("b", {}, r.code), h("span", {}, m.team)),
      h("td", { class: "win" }, h("div", { class: "bar-in", style: `width:${Math.min(100, r.win * 160)}%` }), h("span", {}, pct(r.win))),
      h("td", {}, pct(r.podium)), h("td", {}, pct(r.points, 0)), h("td", {}, pct(r.dnf, 0)), h("td", {}, m.exp_pos.toFixed(1)),
      h("td", { class: m.delta_prev < 0 ? "dn" : "up" }, m.delta_prev == null ? "–" : pts(m.delta_prev)),
      h("td", {}, ["pre", "practice", "quali"].map(k => m.stages[k] == null ? "–" : Math.round(m.stages[k] * 100)).join("→"))));
  });
  wrap.append(table); sec.append(wrap);
  return sec;
}
function redrawMatrix() { $("#matrix").replaceWith(matrix()); }

// ---------- strategy lab ----------
function lab() {
  const sec = h("section", { class: "sec", id: "whatif" }, h("h3", {}, "Race scenario controls", h("small", {}, "simulation parameters · recalculates in your browser")));
  if (!S.paid) {
    sec.append(h("div", { class: "whatif locked-panel", "aria-disabled": "true" },
      h("p", {}, "Slide rain probability and safety-car risk, simulate grid penalties, and watch every driver's win, podium and points odds move. Pass holders only.")),
      h("div", { class: "lockcta" }, h("span", {}, "The strategy lab is part of both passes."), h("button", { class: "btn primary", onclick: () => openCheckout() }, "Unlock")));
    return sec;
  }
  const w = S.paid.whatif;
  const slider = (key, label) => h("div", { class: "ctl" },
    h("label", { for: `s-${key}` }, h("span", {}, label), h("span", { class: "num", id: `v-${key}` }, `${S.whatif[key]}%`)),
    h("input", { type: "range", id: `s-${key}`, min: 0, max: 100, step: 1, value: S.whatif[key],
      oninput: e => { S.whatif[key] = +e.target.value; $(`#v-${key}`).textContent = `${S.whatif[key]}%`; redrawMatrix(); } }));
  const panel = h("div", { class: "whatif" },
    h("div", { class: "assumed" }, `SIMULATION PARAMETERS ARE ASSUMED, NOT FITTED (${w.assumptions.calibration}). Use for direction, not as a forecast.`),
    slider("rain_pct", "Rain probability"), slider("sc_pct", "Safety-car / VSC risk"));
  if (w.grid_penalty_available) {
    panel.append(h("div", { class: "ctl" }, h("label", {}, h("span", {}, "Grid penalty simulator (places back)")),
      h("div", { class: "pens" }, w.drivers.slice().sort((a, b) => b.score - a.score).slice(0, 8).map(d => h("label", {}, d.code,
        h("input", { type: "number", min: 0, max: 20, value: S.whatif.penalties[d.code] ?? 0, "aria-label": `${d.code} grid penalty`,
          oninput: e => { S.whatif.penalties[d.code] = Math.max(0, Math.min(20, +e.target.value || 0)); redrawMatrix(); } }))))));
  } else panel.append(h("p", { class: "note" }, "Grid penalties unlock once the starting grid is set (post-quali)."));
  panel.append(h("button", { onclick: () => { S.whatif = { rain_pct: w.neutral.rain_pct, sc_pct: w.neutral.sc_pct, penalties: {} }; render(); } }, "Reset"));
  sec.append(panel);
  return sec;
}

// ---------- the receipts ----------
function receiptCards() {
  const cards = [];
  for (const c of S.scorecards.slice().reverse()) {
    const sc = c.scorecard, q = sc.stages.quali ?? Object.values(sc.stages).at(-1);
    const result = sc.result.slice(0, 3);
    const call = q.podium_picks;
    cards.push(h("article", { class: "receipt" },
      h("header", {}, h("h4", {}, c.gp.name), h("span", { class: "pill" }, c.gp.race_date)),
      h("div", { class: "cols" },
        h("div", {}, h("h5", {}, `Model call · ${q.status}`), call.map((code, i) =>
          h("div", { class: "pos" }, h("span", { class: result.some(r => r.code === code) ? "hit" : "miss" }, `P${i + 1} ${code}`), h("span", {}, i === 0 ? pct(q.favourite_win, 0) : "")))),
        h("div", {}, h("h5", {}, "Podium result"), result.map(r => h("div", { class: "pos" }, h("span", {}, `P${r.position} ${r.code}`), h("span", { class: "miss" }, `grid ${r.grid ?? "–"}`))))),
      h("footer", {}, `${q.podium_hits}/3 podium picks right · winner ${sc.winner} was ranked ${q.winner_rank} at ${pct(q.winner_win, 0)}${q.winner_rank === 1 ? "" : " (not the called favourite)"}`)));
  }
  return cards;
}
function receipts() {
  const n = S.scorecards.length;
  const winnerTop3 = S.scorecards.filter(c => (c.scorecard.stages.quali ?? Object.values(c.scorecard.stages).at(-1)).winner_rank <= 3).length;
  const picks = S.scorecards.reduce((a, c) => a + (c.scorecard.stages.quali ?? Object.values(c.scorecard.stages).at(-1)).podium_hits, 0);
  const sec = h("section", { class: "sec", id: "receipts" }, h("h3", {}, "The receipts", h("small", {}, "model call vs podium result · every graded race, hits and misses")),
    h("p", {}, h("span", { class: "verified" }, "✓ Verified"), " ",
      `Forecasts are saved and timestamped in the public git history before lights-out, then graded. Graded so far: ${n} race${n === 1 ? "" : "s"}; winner inside the model's top 3 in ${winnerTop3}/${n}; ${picks}/${3 * n} podium picks right.`));
  sec.append(h("div", { class: "receipts" }, receiptCards()),
    h("p", { class: "note" }, n < 5 ? "Small sample: a few races prove nothing either way. This page grows after every race and never hides a miss." : "Every graded race is shown, hits and misses."));
  return sec;
}

// ---------- engine telemetry drawer ----------
function hood() {
  const f = S.free, hd = f.hood;
  if (!hd) return null;
  const d = h("details", { class: "hood" }, h("summary", {}, "Engine telemetry / Under the hood"));
  const rows = S.scorecards.find(c => c.gp.id === S.gp)?.scorecard.stages;
  d.append(h("div", { class: "inner" },
    h("p", {}, h("b", {}, "Model: "), hd.model_label), h("p", {}, h("b", {}, "Benchmark: "), hd.benchmark),
    h("p", {}, h("b", {}, "Intervals: "), `${hd.intervals.method} (${hd.intervals.n_sims.toLocaleString()} sims). Model uncertainty: ${hd.intervals.model_uncertainty}.`),
    rows ? h("div", { class: "tablewrap" }, h("table", {}, h("thead", {}, h("tr", {}, ["Moment", "Win log loss", "Grid-slot baseline", "Verdict"].map(x => h("th", { scope: "col" }, x)))),
      h("tbody", {}, Object.values(rows).map(st => h("tr", {}, h("td", {}, st.status), h("td", {}, st.win_logloss.toFixed(4)), h("td", {}, st.b0_win_logloss.toFixed(4)),
        h("td", {}, Math.abs(st.win_logloss - st.b0_win_logloss) <= 1e-4 ? "same as the baseline" : st.win_logloss < st.b0_win_logloss ? "better" : "worse")))))) : null,
    h("ul", {}, hd.limits.map(x => h("li", {}, x))),
    S.paid ? h("p", { class: "note mono" }, `Checks: Σwin ${S.paid.checks.sum_win}, Σpodium ${S.paid.checks.sum_podium}, NaN ${S.paid.checks.nan_count}.`) : null));
  return h("section", { class: "sec" }, d);
}

// ---------- checkout modal ----------
function openCheckout(focus) {
  $("#checkout")?.remove();
  const dlg = h("dialog", { id: "checkout", "aria-labelledby": "co-title" });
  const feats = { weekend: ["Full 20-driver win / podium / points / DNF grid", "Complete pitwall briefing for every session", "Strategy lab: rain, safety car, grid penalties"],
                  season: ["Everything in the Weekend Pass, every race of the season", "Pre → Practice → Quali shifts across the calendar", "Post-race receipts and scorecards"] };
  const plans = h("div", { class: "plans" }, S.products.map(p => h("div", { class: "plan" + (p.kind === "season" ? " best" : "") },
    h("h4", {}, p.title), h("div", { class: "price num" }, inr(p.price_paise)),
    h("ul", {}, (feats[p.kind] ?? []).map(x => h("li", {}, x))),
    h("button", { class: "btn primary big", "data-product": p.id, onclick: () => pay(p, dlg) }, api.live() ? (api.signedIn() ? "Pay with UPI / card" : "Sign in with Google to buy") : "Preview this pass"),
    h("div", { class: "tbc" }, p.kind === "weekend" ? `One race weekend: ${S.free?.gp.name ?? ""}` : "One-off payment, no subscription"))));
  dlg.append(h("div", { class: "dh" }, h("h3", { id: "co-title" }, "Unlock the pitwall"), h("button", { onclick: () => dlg.close(), "aria-label": "Close" }, "✕")),
    h("div", { class: "db" }, plans, h("p", { class: "note" }, api.live() ? ["Secure payment by Razorpay (UPI, cards, netbanking). Access unlocks as soon as the payment is confirmed. See the ", h("a", { href: "legal/refunds.html" }, "refund policy"), "."] : "Demo mode: no payment is taken. Buttons switch on the preview pass.")));
  document.body.append(dlg); dlg.showModal();
  if (focus) dlg.querySelector(`[data-product^="${focus}"]`)?.focus();
}
async function pay(p, dlg) {
  try {
    if (api.live() && !api.signedIn()) { await api.signInGoogle(); return; }
    const out = await api.buy(p.id, S.gp);
    dlg.close();
    if (out === "demo") { await pick(S.gp, S.stage); toast("Preview pass on. No payment taken in demo mode."); return; }
    toast("Payment received. Unlocking…");
    for (let i = 0; i < 12; i++) { await new Promise(r => setTimeout(r, 1500)); await pick(S.gp, S.stage); if (S.paid) return; }
    toast("Still confirming: access appears as soon as the payment is verified.");
  } catch (e) { toast(e.message || "Payment did not complete"); }
}

// ---------- render ----------
function result() {
  const res = S.free.scorecard.result;
  return h("section", { class: "sec" }, h("h3", {}, "Race result"), h("div", { class: "tablewrap" }, h("table", {},
    h("thead", {}, h("tr", {}, ["Pos", "Drv", "Grid", "Status"].map(x => h("th", { scope: "col" }, x)))),
    h("tbody", {}, res.map(r => h("tr", {}, h("td", {}, String(r.position)), h("td", { class: "drv" }, h("b", {}, r.code)), h("td", {}, String(r.grid ?? "–")), h("td", {}, r.status)))))));
}
function render() {
  S.route = route();
  const root = $("#app"); clearInterval(S.timer); root.replaceChildren();
  const main = h("main", { class: "wrap" });
  if (S.route === "lab") main.append(h("div", { class: "board", style: "margin-bottom:0" }, h("header", {}, h("h2", {}, "Strategy lab"), h("span", { class: "pill now" }, S.free.gp.name), h("span", { class: "pill" }, S.free.status))), lab(), S.paid ? matrix() : null);
  else if (S.route === "receipts") main.append(receipts());
  else {
    main.append(hero());
    if (S.stage === "race") main.append(result(), receipts());
    else main.append(briefing(), matrix(), lab(), hood());
  }
  if (S.route !== "home") main.append(hood());
  const demo = api.live() ? null : h("div", { class: "demo-flag" }, "DEMO · example data from public Qatar 2026 records · no payments · " + (S.paid ? "preview pass on" : "free view"));
  root.append(...[demo, topbar(), main, footer()].filter(Boolean));
}

async function boot() {
  theme();
  try {
    await api.init();
    [S.index, S.scorecards, S.products] = await Promise.all([api.loadIndex(), api.loadScorecards(), api.loadProducts()]);
    const params = new URLSearchParams(location.search);
    if (params.get("pass") === "1" && !api.live()) api.setPreview(true);
    const g = S.index.gps.at(-1);
    await pick(params.get("gp") ?? g.gp_id, params.get("stage") ?? g.sessions.filter(s => s !== "race").at(-1));
    addEventListener("hashchange", render);
    document.addEventListener("pw-auth", () => pick(S.gp, S.stage));
  } catch (e) { $("#app").replaceChildren(h("p", { class: "wrap" }, "Could not load the pit board. ", String(e.message ?? e))); }
}
boot();
