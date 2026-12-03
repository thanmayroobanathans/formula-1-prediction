import * as api from "./api.js";
import { scenario } from "./whatif.js";
import { CONFIG } from "../config.js";

const $ = (s, r = document) => r.querySelector(s);
const pct = (x, d = 1) => (x * 100).toFixed(d) + "%";
const inr = p => "₹" + (p / 100).toFixed(0);
const TEAM = { Mercedes: "#27F4D2", McLaren: "#FF8000", "Red Bull": "#3671C6", Ferrari: "#E8002D", Williams: "#64C4FF",
  "Racing Bulls": "#6692FF", "Aston Martin": "#229971", Haas: "#B6BABD", Audi: "#F50537", Cadillac: "#C8C8C8", Alpine: "#0093CC" };
const teamColor = t => TEAM[t] ?? "#9AA0AB";

function h(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs ?? {})) {
    if (k === "class") e.className = v;
    else if (k === "html") e.innerHTML = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v === true) e.setAttribute(k, "");
    else if (v !== false && v != null) e.setAttribute(k, v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) e.append(kid.nodeType ? kid : document.createTextNode(kid));
  return e;
}
const toast = msg => { const t = h("div", { class: "toast", role: "status" }, msg); document.body.append(t); setTimeout(() => t.remove(), 4000); };
const ICON = {
  home: '<svg viewBox="0 0 24 24"><path d="M4 12l8-8 8 8M6 10v10h12V10"/></svg>',
  lab: '<svg viewBox="0 0 24 24"><path d="M4 7h10M18 7h2M4 17h2M10 17h10M14 4v6M8 14v6"/></svg>',
  receipts: '<svg viewBox="0 0 24 24"><path d="M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6"/></svg>',
  replay: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M10 8.5l6 3.5-6 3.5z"/></svg>' };

const S = { index: null, gp: null, stage: null, free: null, paid: null, scorecards: [], products: [], route: "home",
            whatif: { rain_pct: null, sc_pct: null, penalties: {} }, timer: null };

function theme() { let t = null; try { t = localStorage.getItem("pw-theme"); } catch { /* blocked */ } if (t) document.documentElement.dataset.theme = t; }
function toggleTheme() {
  const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("pw-theme", next); } catch { /* ignore */ }
}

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
const NAV = [["home", "Pitwall", ICON.home], ["lab", "Strategy lab", ICON.lab], ["receipts", "Receipts", ICON.receipts]];
function topbar() {
  const gps = S.index.gps;
  return h("div", { class: "bar" }, h("div", { class: "wrap" },
    h("a", { class: "brand", href: "#/" }, h("span", {}, "pit", h("b", {}, "wall"))),
    h("nav", { class: "nav", "aria-label": "Main" }, NAV.map(([r, label]) => h("a", { href: r === "home" ? "#/" : `#/${r}`, "aria-current": S.route === r ? "page" : null }, label)),
      h("a", { href: CONFIG.replayUrl }, "Race replay ↗")),
    h("span", { class: "grow" }),
    h("label", { class: "sr", for: "gp" }, "Grand Prix"),
    h("select", { id: "gp", onchange: e => pick(e.target.value, S.stage) },
      gps.map(g => h("option", { value: g.gp_id, selected: g.gp_id === S.gp }, `${g.season} · ${g.name.replace(" Grand Prix", " GP")}`))),
    S.paid ? h("span", { class: "status live" }, "PASS ACTIVE") : h("button", { class: "btn primary", onclick: () => openCheckout() }, "Unlock"),
    api.live() && (api.signedIn() ? h("button", { class: "pillbtn", onclick: () => api.signOut() }, "Sign out") : h("button", { class: "pillbtn", onclick: googleIn }, "Sign in with Google"))));
}
async function togglePreview(on) { api.setPreview(on); await pick(S.gp, S.stage); }
async function googleIn() { try { await api.signInGoogle(); } catch (e) { toast(e.message); } }

function tabbar() {
  const link = (r, label, icon) => h("a", { href: r === "home" ? "#/" : `#/${r}`, "aria-current": S.route === r ? "page" : null, html: icon + `<span>${label}</span>` });
  return h("nav", { class: "tabs", "aria-label": "Sections" }, NAV.map(([r, l, i]) => link(r, l, i)),
    h("a", { href: CONFIG.replayUrl, html: ICON.replay + "<span>Replay</span>" }));
}
function footer() {
  return h("footer", { class: "site" }, h("div", { class: "wrap" },
    h("div", { class: "foot-links" }, ["terms", "privacy", "refunds", "disclaimer"].map(p =>
      h("a", { href: `legal/${p}.html` }, { terms: "Terms", privacy: "Privacy", refunds: "Refund policy", disclaimer: "Non-affiliation" }[p])),
      h("a", { href: "#", onclick: e => { e.preventDefault(); toggleTheme(); } }, "Light / dark")),
    "Independent motorsport race-strategy analytics. Forecasts are statistical, not guarantees. Not affiliated with, endorsed by or connected to Formula 1, the FIA or any team. Open-source engine: ",
    h("a", { href: "https://github.com/thanmayroobanathans/formula-1-prediction" }, "pitwall-f1"), "."));
}

// ---------- hero ----------
function countdown(dateStr) {
  const target = Date.parse(dateStr + "T13:00:00Z");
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
function stepper() {
  const g = S.index.gps.find(x => x.gp_id === S.gp);
  const labels = { pre: ["Pre", "PRE-WEEKEND"], practice: ["Practice", "POST-PRACTICE"], quali: ["Quali", "POST-QUALI"], race: ["Race", "SCORECARD"] };
  return h("div", { class: "stepper", role: "group", "aria-label": "Forecast session" },
    ["pre", "practice", "quali", "race"].map(s => h("button", { "aria-pressed": String(S.stage === s), disabled: !g.sessions.includes(s), onclick: () => pick(S.gp, s) },
      h("i"), labels[s][0], h("small", {}, labels[s][1]))));
}
function hero() {
  const f = S.free, g = f.gp, top = f.top3 ?? [];
  const over = Date.parse(g.race_date + "T13:00:00Z") < Date.now();
  const max = Math.max(...top.map(t => t.win), 0.01);
  const box = h("section", { class: "hero", id: "hero" },
    h("div", { class: "hero-top" }, h("div", {},
      h("div", { class: "kicker" }, over ? "Latest Grand Prix · live pitwall model" : "Next Grand Prix · live pitwall model"),
      h("h1", { style: "margin-top:10px" }, g.name), h("div", { class: "sub" }, `${g.circuit ?? ""} · ${g.race_date} · ${f.status}`)),
      countdown(g.race_date)),
    stepper());
  if (S.stage !== "race") box.append(h("div", { class: "podium" }, top.map((t, i) => h("div", { class: "pcard" + (i === 0 ? " first" : ""), style: `--team:${teamColor(t.team)}` },
    h("div", { class: "rank" }, `P${t.rank} · WIN CHANCE`), h("div", { class: "code" }, t.code),
    h("div", { class: "team" }, `${t.name} · ${t.team}`), h("div", { class: "pct num" }, pct(t.win)),
    h("i", { class: "meter", "aria-hidden": "true" }, h("u", { style: `width:${(t.win / max) * 100}%` }))))));
  return box;
}

// ---------- briefing ----------
function briefing() {
  const f = S.free, n = f.locked?.briefing_items ?? 0;
  const sec = h("section", { class: "sec", id: "briefing" }, h("div", { class: "head" }, h("h3", {}, "Pitwall briefing"),
    h("small", {}, S.paid ? "Full brief" : `1 of ${Math.max(n, 1)} lines free`)));
  const grid = h("div", { class: "brief" });
  const card = (tag, text, cls = "") => h("div", { class: "bcard " + cls }, h("div", { class: "tag" }, tag), h("p", {}, text));
  if (S.paid) {
    for (const t of S.paid.takeaways) { const [tag, ...rest] = t.text.split(": "); grid.append(card(tag, rest.join(": "))); }
    for (const m of S.paid.coverage.missing) grid.append(card(m.replaceAll("_", " ").toUpperCase(), "Not yet measured. Shown so you know what this briefing does not cover.", "nm"));
  } else {
    if (f.teaser) { const [tag, ...rest] = f.teaser.text.split(": "); grid.append(card(tag, rest.join(": "))); }
    for (let i = 1; i < Math.max(n, 3); i++) grid.append(card("LOCKED", "Pace advantage and qualifying-to-race delta for the whole field.", "locked"));
  }
  sec.append(grid);
  return sec;
}

// ---------- driver grid ----------
function row(pos, r, extra = "") {
  const li = h("li", { class: "drv-row" + extra, style: `--team:${teamColor(r.team)}` },
    h("span", { class: "pos" }, String(pos)), h("span", { class: "stripe" }),
    h("div", { class: "who" }, h("b", {}, r.code), h("small", {}, `${r.name ?? ""} · ${r.team}`)),
    h("div", { class: "win" }, h("b", { class: "num" }, pct(r.win)), h("i", { class: "meter" }, h("u", { style: `width:${Math.min(100, r.win * 160)}%` }))));
  if (r.podium != null) li.append(h("div", { class: "more" },
    h("span", {}, "Podium ", h("b", {}, pct(r.podium, 0))), h("span", {}, "Points ", h("b", {}, pct(r.points, 0))), h("span", {}, "DNF ", h("b", {}, pct(r.dnf, 0))),
    h("span", {}, "Exp P", h("b", {}, r.exp_pos.toFixed(1))),
    r.delta_prev != null && Math.abs(r.delta_prev) >= 0.0005 ? h("span", { class: "delta " + (r.delta_prev < 0 ? "dn" : "up") }, `${r.delta_prev < 0 ? "▼" : "▲"} ${Math.abs(r.delta_prev * 100).toFixed(1)} vs last session`) : null));
  return li;
}
function matrix() {
  const f = S.free;
  const sec = h("section", { class: "sec", id: "matrix" }, h("div", { class: "head" }, h("h3", {}, "Full grid"),
    h("small", {}, S.paid ? "Win · podium · points · DNF for every driver" : "Top 3 free · the other 17 are in the pass")));
  const list = h("ol", { class: "rows" });
  if (!S.paid) {
    f.top3.forEach(t => list.append(row(t.rank, t)));
    sec.append(list);
    const hidden = Math.min(f.locked?.hidden_drivers ?? 17, 7), widths = [78, 61, 52, 47, 39, 33, 29];
    const ghost = h("div", { class: "ghost", "aria-hidden": "true" }, Array.from({ length: hidden }, (_, i) =>
      h("div", {}, h("span", {}, `${i + 4}`), h("i", { class: "w", style: `width:${widths[i % widths.length]}%` }), h("i"))));
    const price = k => inr(S.products.find(p => p.kind === k)?.price_paise ?? 0);
    sec.append(h("div", { class: "gate" }, ghost, h("div", { class: "unlock" }, h("div", { class: "card" },
      h("div", { class: "kicker", style: "justify-content:center" }, "P4–P20 locked"),
      h("h3", {}, "Unlock the full 20-driver grid"),
      h("p", {}, "Every driver's win, podium, points and retirement odds, the full pitwall briefing and the strategy lab."),
      h("div", { class: "row" },
        h("button", { class: "btn primary big", onclick: () => openCheckout("weekend") }, `${price("weekend")} · Weekend Pass`),
        h("button", { class: "btn big", onclick: () => openCheckout("season") }, `${price("season")} · Season Pass`)),
      h("p", { class: "fine" }, "One-off payment. No subscription.")))));
    return sec;
  }
  const rows = scenario(S.paid.drivers, S.paid.whatif, S.whatif).map(r => ({ ...S.paid.drivers.find(d => d.code === r.code), ...r, base: S.paid.drivers.find(d => d.code === r.code).win }));
  rows.sort((a, b) => b.win - a.win).forEach((r, i) => list.append(row(i + 1, r, Math.abs(r.win - r.base) > 0.0005 ? " changed" : "")));
  sec.append(list);
  return sec;
}
function redrawMatrix() { $("#matrix").replaceWith(matrix()); const m = $("#movers"); if (m) m.replaceWith(movers()); }

// ---------- strategy lab ----------
function movers() {
  const base = S.paid.drivers, now = scenario(base, S.paid.whatif, S.whatif);
  const d = now.map(r => ({ code: r.code, d: r.win - base.find(b => b.code === r.code).win })).filter(x => Math.abs(x.d) >= 0.0005).sort((a, b) => b.d - a.d);
  const chips = [...d.slice(0, 3), ...d.slice(-3).filter(x => x.d < 0)];
  return h("div", { class: "movers", id: "movers", "aria-live": "polite" },
    chips.length ? chips.map(x => h("span", { class: "chip " + (x.d < 0 ? "dn" : "up") }, x.code + " ", h("b", {}, `${x.d < 0 ? "−" : "+"}${Math.abs(x.d * 100).toFixed(1)} pts`)))
                 : h("span", { class: "note" }, "Move a slider to see who gains and who loses."));
}
function lab() {
  const sec = h("section", { class: "sec", id: "whatif" }, h("div", { class: "head" }, h("h3", {}, "Race scenario controls"), h("small", {}, "Simulation parameters · recalculates in your browser")));
  if (!S.paid) {
    sec.append(h("div", { class: "lockedlab" },
      h("p", { style: "margin:0" }, "Slide rain probability and safety-car risk, simulate grid penalties, and watch every driver's win, podium and points odds move."),
      h("div", { class: "fake", "aria-hidden": "true" }, h("i"), h("i"), h("i")),
      h("button", { class: "btn primary", onclick: () => openCheckout() }, "Unlock the strategy lab")));
    return sec;
  }
  const w = S.paid.whatif;
  const slider = (key, label) => h("div", { class: "ctl" },
    h("label", { for: `s-${key}` }, h("span", {}, label), h("span", { class: "num", id: `v-${key}` }, `${S.whatif[key]}%`)),
    h("input", { type: "range", id: `s-${key}`, min: 0, max: 100, step: 1, value: S.whatif[key],
      oninput: e => { S.whatif[key] = +e.target.value; $(`#v-${key}`).textContent = `${S.whatif[key]}%`; redrawMatrix(); } }));
  const panel = h("div", { class: "lab" },
    h("div", { class: "assumed" }, "Simulation parameters are ASSUMED, NOT FITTED to data. Use them for direction, not as a forecast."),
    slider("rain_pct", "Rain probability"), slider("sc_pct", "Safety-car / VSC risk"));
  if (w.grid_penalty_available) {
    panel.append(h("div", { class: "ctl" }, h("label", {}, h("span", {}, "Grid penalty simulator"), h("span", { class: "note" }, "places back")),
      h("div", { class: "pens" }, w.drivers.slice().sort((a, b) => b.score - a.score).slice(0, 8).map(d => h("label", {}, d.code,
        h("input", { type: "number", min: 0, max: 20, value: S.whatif.penalties[d.code] ?? 0, "aria-label": `${d.code} grid penalty`,
          oninput: e => { S.whatif.penalties[d.code] = Math.max(0, Math.min(20, +e.target.value || 0)); redrawMatrix(); } }))))));
  } else panel.append(h("p", { class: "note" }, "Grid penalties unlock once the starting grid is set (post-quali)."));
  panel.append(movers(), h("button", { class: "btn", onclick: () => { S.whatif = { rain_pct: w.neutral.rain_pct, sc_pct: w.neutral.sc_pct, penalties: {} }; render(); } }, "Reset"));
  sec.append(panel);
  return sec;
}

// ---------- receipts ----------
const qStage = c => c.scorecard.stages.quali ?? Object.values(c.scorecard.stages).at(-1);
function receiptCards() {
  return S.scorecards.slice().reverse().map(c => {
    const sc = c.scorecard, q = qStage(c), result = sc.result.slice(0, 3);
    return h("article", { class: "receipt" },
      h("header", {}, h("h4", {}, c.gp.name), h("span", { class: "pill" }, c.gp.race_date)),
      h("div", { class: "cols" },
        h("div", {}, h("h5", {}, `Model call · ${q.status}`), q.podium_picks.map((code, i) =>
          h("div", { class: "pos" }, h("span", { class: result.some(r => r.code === code) ? "hit" : "miss" }, `P${i + 1} ${code}`), h("span", {}, i === 0 ? pct(q.favourite_win, 0) : "")))),
        h("div", {}, h("h5", {}, "Podium result"), result.map(r => h("div", { class: "pos" }, h("span", {}, `P${r.position} ${r.code}`), h("span", { class: "miss" }, `grid ${r.grid ?? "–"}`))))),
      h("footer", {}, `${q.podium_hits}/3 podium picks right · winner ${sc.winner} was ranked ${q.winner_rank} at ${pct(q.winner_win, 0)}${q.winner_rank === 1 ? "" : " (not the called favourite)"}`));
  });
}
function receipts() {
  const n = S.scorecards.length, winnerTop3 = S.scorecards.filter(c => qStage(c).winner_rank <= 3).length, picks = S.scorecards.reduce((a, c) => a + qStage(c).podium_hits, 0);
  return h("section", { class: "sec", id: "receipts" }, h("div", { class: "head" }, h("h3", {}, "The receipts"), h("small", {}, "Model call vs podium result · hits and misses")),
    h("p", {}, h("span", { class: "verified" }, "✓ Verified"), " ",
      `Forecasts are saved and timestamped in the public git history before lights-out, then graded. Graded so far: ${n} race${n === 1 ? "" : "s"}; winner inside the model's top 3 in ${winnerTop3}/${n}; ${picks}/${3 * n} podium picks right.`),
    h("div", { class: "receipts" }, receiptCards()),
    h("p", { class: "note" }, n < 5 ? "Small sample: a few races prove nothing either way. This page grows after every race and never hides a miss." : "Every graded race is shown, hits and misses."));
}

// ---------- engine telemetry ----------
function hood() {
  const f = S.free, hd = f.hood;
  if (!hd) return null;
  const rows = S.scorecards.find(c => c.gp.id === S.gp)?.scorecard.stages;
  return h("section", { class: "sec" }, h("details", { class: "hood" }, h("summary", {}, "Engine telemetry / Under the hood"), h("div", { class: "inner" },
    h("p", {}, h("b", {}, "Model: "), hd.model_label), h("p", {}, h("b", {}, "Benchmark: "), hd.benchmark),
    h("p", {}, h("b", {}, "Intervals: "), `${hd.intervals.method} (${hd.intervals.n_sims.toLocaleString()} sims). Model uncertainty: ${hd.intervals.model_uncertainty}.`),
    rows ? h("div", { class: "tablewrap" }, h("table", {}, h("thead", {}, h("tr", {}, ["Moment", "Win log loss", "Grid-slot baseline", "Verdict"].map(x => h("th", { scope: "col" }, x)))),
      h("tbody", {}, Object.values(rows).map(st => h("tr", {}, h("td", {}, st.status), h("td", {}, st.win_logloss.toFixed(4)), h("td", {}, st.b0_win_logloss.toFixed(4)),
        h("td", {}, Math.abs(st.win_logloss - st.b0_win_logloss) <= 1e-4 ? "same as the baseline" : st.win_logloss < st.b0_win_logloss ? "better" : "worse")))))) : null,
    h("ul", {}, hd.limits.map(x => h("li", {}, x))),
    S.paid ? h("p", { class: "note mono" }, `Checks: Σwin ${S.paid.checks.sum_win}, Σpodium ${S.paid.checks.sum_podium}, NaN ${S.paid.checks.nan_count}.`) : null)));
}

// ---------- checkout ----------
function openCheckout(focus) {
  $("#checkout")?.remove();
  const dlg = h("dialog", { id: "checkout", "aria-labelledby": "co-title" });
  const feats = { weekend: ["Full 20-driver win / podium / points / DNF grid", "Complete pitwall briefing, every session", "Strategy lab: rain, safety car, grid penalties"],
                  season: ["Everything in the Weekend Pass", "Every race of the season", "Pre → Practice → Quali shifts and receipts"] };
  const plans = h("div", { class: "plans" }, S.products.map(p => h("div", { class: "plan" + (p.kind === "season" ? " best" : "") },
    h("h4", {}, p.title), h("div", { class: "price num" }, inr(p.price_paise)), h("ul", {}, (feats[p.kind] ?? []).map(x => h("li", {}, x))),
    h("button", { class: "btn primary big", "data-product": p.id, onclick: () => pay(p, dlg) }, api.live() ? (api.signedIn() ? "Pay with UPI / card" : "Sign in with Google to buy") : "Preview this pass"),
    h("div", { class: "tbc" }, p.kind === "weekend" ? `One race weekend: ${S.free?.gp.name ?? ""}` : "One-off payment, no subscription"))));
  dlg.append(h("div", { class: "dh" }, h("h3", { id: "co-title" }, "Unlock the pitwall"), h("button", { class: "pillbtn", onclick: () => dlg.close(), "aria-label": "Close" }, "✕")),
    h("div", { class: "db" }, plans, h("p", { class: "note" }, api.live()
      ? ["Secure payment by Razorpay (UPI, cards, netbanking). Access unlocks as soon as the payment is confirmed. See the ", h("a", { href: "legal/refunds.html" }, "refund policy"), "."]
      : "Demo mode: no payment is taken. These buttons switch on a local preview pass.")));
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
  return h("section", { class: "sec" }, h("div", { class: "head" }, h("h3", {}, "Race result")), h("div", { class: "tablewrap" }, h("table", {},
    h("thead", {}, h("tr", {}, ["Pos", "Drv", "Grid", "Status"].map(x => h("th", { scope: "col" }, x)))),
    h("tbody", {}, res.map(r => h("tr", {}, h("td", {}, String(r.position)), h("td", {}, r.code), h("td", {}, String(r.grid ?? "–")), h("td", {}, r.status)))))));
}
function render() {
  S.route = route();
  const root = $("#app"); clearInterval(S.timer); root.replaceChildren();
  const main = h("main", { class: "wrap" });
  if (S.route === "lab") main.append(h("section", { class: "hero", style: "padding:20px" }, h("div", { class: "kicker" }, `${S.free.gp.name} · ${S.free.status}`), h("h1", { style: "margin-top:8px;font-size:44px" }, "Strategy lab")), lab(), S.paid ? matrix() : null);
  else if (S.route === "receipts") main.append(receipts());
  else {
    main.append(hero());
    if (S.stage === "race") main.append(result(), receipts());
    else main.append(briefing(), matrix(), lab());
  }
  main.append(hood());
  const demo = api.live() ? null : h("div", { class: "demo-flag" }, "Demo · example data from public Qatar 2026 records · no payments · " +
    (S.paid ? "preview pass on" : "free view"));
  root.append(...[demo, topbar(), main, footer(), tabbar()].filter(Boolean));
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
