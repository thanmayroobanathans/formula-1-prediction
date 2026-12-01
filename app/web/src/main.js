import * as api from "./api.js";
import { scenario } from "./whatif.js";

const $ = (s, r = document) => r.querySelector(s);
const pct = (x, d = 1) => (x * 100).toFixed(d) + "%";
const pts = x => (x >= 0 ? "+" : "−") + Math.abs(x * 100).toFixed(1);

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
const toast = msg => { const t = h("div", { class: "toast", role: "status" }, msg); document.body.append(t); setTimeout(() => t.remove(), 3500); };

const S = { index: null, gp: null, stage: null, free: null, paid: null, scorecards: [], whatif: { rain_pct: null, sc_pct: null, penalties: {} }, products: [] };

// ---------- theme ----------
function theme() {
  let saved = null;
  try { saved = localStorage.getItem("pw-theme"); } catch { /* storage blocked: fine */ }
  if (saved) document.documentElement.dataset.theme = saved;
}
function toggleTheme() {
  const dark = matchMedia("(prefers-color-scheme: dark)").matches;
  const cur = document.documentElement.dataset.theme ?? (dark ? "dark" : "light");
  const next = cur === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("pw-theme", next); } catch { /* ignore */ }
}

// ---------- state ----------
async function pick(gp, stage) {
  S.gp = gp; S.stage = stage;
  const sessions = S.index.gps.find(g => g.gp_id === gp).sessions;
  if (!sessions.includes(stage)) S.stage = sessions.filter(s => s !== "race").at(-1) ?? sessions[0];
  S.free = await api.loadFree(S.gp, S.stage);
  S.paid = S.stage === "race" ? null : await api.loadPaid(S.gp, S.stage);
  S.whatif = { rain_pct: S.paid?.whatif.neutral.rain_pct ?? null, sc_pct: S.paid?.whatif.neutral.sc_pct ?? null, penalties: {} };
  render();
}

// ---------- components ----------
function topbar() {
  const gps = S.index.gps;
  return h("div", { class: "bar" }, h("div", { class: "wrap" },
    h("a", { class: "brand", href: "./" }, "pit", h("b", {}, "wall"), " passes"),
    h("label", { class: "sr", for: "gp" }, "Grand Prix"),
    h("select", { id: "gp", onchange: e => pick(e.target.value, S.stage) },
      gps.map(g => h("option", { value: g.gp_id, selected: g.gp_id === S.gp }, `${g.season} R${g.round} · ${g.name}`))),
    h("span", { class: "grow" }),
    S.paid ? h("span", { class: "badge live" }, "PASS ACTIVE") : h("span", { class: "badge" }, "FREE"),
    api.live() && (api.signedIn()
      ? h("button", { onclick: () => api.signOut() }, "Sign out")
      : h("button", { onclick: signInFlow }, "Sign in")),
    h("button", { onclick: toggleTheme, "aria-label": "Toggle light and dark" }, "◐ Theme")));
}

function stageTabs() {
  const g = S.index.gps.find(x => x.gp_id === S.gp);
  const labels = { pre: "Pre-weekend", practice: "Post-FP2", quali: "Post-quali", race: "Final scorecard" };
  return h("div", { class: "stages", role: "group", "aria-label": "Forecast moment" },
    ["pre", "practice", "quali", "race"].map(s => h("button", {
      "aria-pressed": String(S.stage === s), disabled: !g.sessions.includes(s), onclick: () => pick(S.gp, s) }, labels[s])));
}

function hero() {
  const f = S.free, g = f.gp;
  const top = f.top3 ?? [];
  const max = Math.max(...top.map(t => t.win), 0.01);
  const board = h("div", { class: "board" },
    h("header", {}, h("h2", {}, g.name), h("span", { class: "pill now" }, f.status),
      h("span", { class: "mono note" }, `${g.race_date ?? ""} · ${g.circuit ?? ""}`)),
    stageTabs());
  if (f.kind === "free" && f.session !== "race") {
    board.append(h("div", { class: "podium" }, top.map(t => h("div", {},
      h("div", { class: "rank mono" }, `P${t.rank} · WIN CHANCE`),
      h("div", { class: "code" }, t.code),
      h("div", { class: "team" }, `${t.name} · ${t.team}`),
      h("div", { class: "pct num" }, pct(t.win)),
      h("div", { class: "winbar", "aria-hidden": "true" }, h("i", { style: `width:${(t.win / max) * 100}%` }))))));
    const list = h("ul", { class: "takeaways" });
    if (S.paid) {
      for (const t of S.paid.takeaways) {
        const [tag, ...rest] = t.text.split(": ");
        list.append(h("li", {}, h("span", { class: "tag" }, tag), rest.join(": ")));
      }
      list.append(h("li", { class: "miss" }, `Not yet measured: ${S.paid.coverage.missing.join(", ").replaceAll("_", " ")}.`));
    } else {
      list.append(h("li", {}, h("span", { class: "tag" }, "LOCKED"),
        "Pace delta, grid impact, weather risk and retirement odds are in the pass."));
    }
    board.append(list);
  }
  return board;
}

function table() {
  const f = S.free;
  const locked = !S.paid;
  const rows = locked ? (f.top3 ?? []) : scenario(S.paid.drivers, S.paid.whatif, S.whatif).map((r, i) => ({ ...r, meta: S.paid.drivers.find(d => d.code === r.code) }));
  const head = ["Drv", "Win", "Podium", "Points", "DNF", "Exp pos", "Δ prev", "Pre→FP2→Q"];
  const t = h("table", {},
    h("thead", {}, h("tr", {}, ["Pos", ...head].map(x => h("th", { scope: "col" }, x)))),
    h("tbody", {}));
  const body = t.tBody ?? t.querySelector("tbody");
  if (locked) {
    rows.forEach(r => body.append(h("tr", {},
      h("td", {}, `P${r.rank}`), h("td", { class: "drv" }, h("b", {}, r.code), h("span", {}, r.team)),
      h("td", { class: "win" }, h("span", {}, pct(r.win))), h("td", { colspan: 6 }, "in a pass"))));
    const hidden = f.locked?.hidden_drivers ?? 0;
    for (let i = 0; i < Math.min(hidden, 5); i++) body.append(h("tr", { class: "locked" }, h("td", {}, `P${4 + i}`), h("td", { colspan: 8 }, "LOCKED")));
  } else {
    const sorted = rows.slice().sort((a, b) => b.win - a.win);
    sorted.forEach((r, i) => {
      const m = r.meta, changed = Math.abs(r.win - m.win) > 0.0005;
      body.append(h("tr", { class: changed ? "changed" : "" },
        h("td", {}, String(i + 1)),
        h("td", { class: "drv" }, h("b", {}, r.code), h("span", {}, m.team)),
        h("td", { class: "win" }, h("div", { class: "bar-in", style: `width:${Math.min(100, r.win * 100 * 1.6)}%` }), h("span", {}, pct(r.win))),
        h("td", {}, pct(r.podium)), h("td", {}, pct(r.points, 0)), h("td", {}, pct(r.dnf, 0)),
        h("td", {}, m.exp_pos.toFixed(1)),
        h("td", { class: m.delta_prev < 0 ? "dn" : "up" }, m.delta_prev == null ? "–" : pts(m.delta_prev)),
        h("td", {}, ["pre", "practice", "quali"].map(k => m.stages[k] == null ? "–" : Math.round(m.stages[k] * 100)).join("→"))));
    });
  }
  const sec = h("section", { class: "sec", id: "matrix" },
    h("h3", {}, "Driver probability telemetry",
      h("small", {}, locked ? "top 3 free · full grid in a pass" : "win · podium · points · DNF, all 20 drivers")),
    h("div", { class: "tablewrap" }, t));
  if (locked) sec.append(lockCta());
  return sec;
}

function lockCta() {
  const f = S.free;
  return h("div", { class: "lockcta" },
    h("span", {}, `${f.locked?.hidden_drivers ?? 17} more drivers, shifts between sessions and the what-if tool.`),
    h("a", { class: "btn primary", href: "#pricing" }, "See passes"));
}

function whatifPanel() {
  const sec = h("section", { class: "sec", id: "whatif" }, h("h3", {}, "What-if", h("small", {}, "recalculates in your browser")));
  if (!S.paid) {
    sec.append(h("div", { class: "whatif locked-panel", "aria-disabled": "true" },
      h("p", {}, "Slide rain and safety-car odds, add grid penalties, watch all 20 win chances move. Included in every pass.")));
    return sec;
  }
  const w = S.paid.whatif;
  const slider = (key, label) => h("div", { class: "ctl" },
    h("label", { for: `s-${key}` }, h("span", {}, label), h("span", { class: "num", id: `v-${key}` }, `${S.whatif[key]}%`)),
    h("input", { type: "range", id: `s-${key}`, min: 0, max: 100, step: 1, value: S.whatif[key],
      oninput: e => { S.whatif[key] = +e.target.value; $(`#v-${key}`).textContent = `${S.whatif[key]}%`; redrawMatrix(); } }));
  const panel = h("div", { class: "whatif" },
    h("div", { class: "assumed" }, `Coefficients are assumptions, not fitted to data (${w.assumptions.calibration}). Treat as direction, not as a forecast.`),
    slider("rain_pct", "Rain chance"), slider("sc_pct", "Safety-car / VSC likelihood"));
  if (w.grid_penalty_available) {
    panel.append(h("div", { class: "ctl" }, h("label", {}, h("span", {}, "Grid penalty (places back)")),
      h("div", { class: "pens" }, w.drivers.slice().sort((a, b) => b.score - a.score).slice(0, 8).map(d => h("label", {}, d.code,
        h("input", { type: "number", min: 0, max: 20, value: S.whatif.penalties[d.code] ?? 0, "aria-label": `${d.code} penalty`,
          oninput: e => { S.whatif.penalties[d.code] = Math.max(0, Math.min(20, +e.target.value || 0)); redrawMatrix(); } }))))));
  } else {
    panel.append(h("p", { class: "note" }, "Grid penalties become available once the starting grid is set (post-quali)."));
  }
  panel.append(h("button", { onclick: () => { S.whatif = { rain_pct: w.neutral.rain_pct, sc_pct: w.neutral.sc_pct, penalties: {} }; render(); } }, "Reset"));
  sec.append(panel);
  return sec;
}
function redrawMatrix() { const old = $("#matrix"); old.replaceWith(table()); }

function scorecard() {
  const card = S.scorecardFor;
  const sec = h("section", { class: "sec", id: "scorecard" }, h("h3", {}, "Track record", h("small", {}, "graded after every race, kept in public")));
  if (!card) { sec.append(h("p", { class: "note" }, "No graded race yet for this weekend.")); return sec; }
  const sc = card.scorecard;
  const cards = h("div", { class: "cards" });
  for (const [k, st] of Object.entries(sc.stages)) {
    const beat = st.win_logloss < st.b0_win_logloss - 1e-4, tie = Math.abs(st.win_logloss - st.b0_win_logloss) <= 1e-4;
    cards.append(h("div", {}, h("h4", {}, st.status),
      h("div", { class: "kv" }, "Favourite", h("b", {}, `${st.favourite} ${pct(st.favourite_win, 0)}`)),
      h("div", { class: "kv" }, "Winner's chance", h("b", {}, `${sc.winner} ${pct(st.winner_win, 0)} (rank ${st.winner_rank})`)),
      h("div", { class: "kv" }, "Podium hits", h("b", {}, `${st.podium_hits}/3`)),
      h("div", { class: "kv" }, "Win log loss", h("b", { class: "num" }, st.win_logloss.toFixed(4))),
      h("div", { class: "kv" }, "Grid-slot baseline", h("b", { class: "num" }, st.b0_win_logloss.toFixed(4))),
      h("div", { class: beat ? "good" : "bad" }, beat ? "Beat the baseline" : tie ? "Same as the baseline (it is the baseline)" : "Worse than the baseline")));
  }
  sec.append(cards, h("p", { class: "note" }, `Result: ${sc.podium.join(" · ")}. ${sc.reading}`));
  return sec;
}

function pricing() {
  const sec = h("section", { class: "sec", id: "pricing" }, h("h3", {}, "Passes", h("small", {}, "one-off payment, no subscription")));
  const plans = h("div", { class: "plans" });
  const feats = {
    weekend: ["All 20 drivers: win, podium, points, DNF", "Pre → Practice → Quali shifts", "What-if sliders and grid penalties", "Plain-language takeaways per session"],
    season: ["Everything in Weekend Pass", "Every race of the season", "Post-race scorecards"] };
  for (const p of S.products) {
    const owned = !!S.paid;
    plans.append(h("div", { class: "plan" }, h("h4", {}, p.title),
      h("div", { class: "price num" }, `₹${(p.price_paise / 100).toFixed(0)}`),
      h("ul", {}, (feats[p.kind] ?? []).map(x => h("li", {}, x))),
      h("button", { class: "btn primary", disabled: owned, onclick: () => purchase(p) }, owned ? "Active" : api.live() ? "Buy" : "Preview this pass"),
      h("div", { class: "tbc" }, api.live() ? "Price shown includes taxes where applicable." : "Demo price. Final pricing is set before launch.")));
  }
  sec.append(plans, h("p", { class: "note" }, "Forecasts are statistical and for information only. Not betting advice. Not affiliated with Formula 1."));
  return sec;
}

function hood() {
  const f = S.free, p = S.paid, hd = f.hood;
  const d = h("details", { class: "hood" }, h("summary", {}, "Under the hood"));
  if (!hd) return null;
  const inner = h("div", { class: "inner" },
    h("p", {}, h("b", {}, "Model: "), hd.model_label),
    h("p", {}, h("b", {}, "Benchmark: "), hd.benchmark),
    h("p", {}, h("b", {}, "Intervals: "), `${hd.intervals.method} (${hd.intervals.n_sims.toLocaleString()} sims). Model uncertainty: ${hd.intervals.model_uncertainty}.`),
    h("ul", {}, hd.limits.map(x => h("li", {}, x))),
    p ? h("p", { class: "note mono" }, `Checks: Σwin ${p.checks.sum_win}, Σpodium ${p.checks.sum_podium}, NaN ${p.checks.nan_count}.`) : null);
  d.append(inner);
  return h("section", { class: "sec" }, d);
}

function render() {
  const root = $("#app");
  root.replaceChildren();
  const demo = !api.live() ? h("div", { class: "demo-flag" }, "DEMO · example data from the public Qatar 2026 records · no payments · " +
    (api.demoHasPass() ? "viewing as pass holder" : "viewing as free visitor")) : null;
  const cardsFor = S.scorecards.find(c => c.gp.id === S.gp);
  S.scorecardFor = cardsFor;
  root.append(...[demo, topbar(), h("main", { class: "wrap" }, hero(),
    S.stage !== "race" ? table() : null, S.stage !== "race" ? whatifPanel() : null,
    scorecard(), pricing(), hood())].filter(Boolean));
  root.append(h("footer", { class: "site" }, h("div", { class: "wrap" },
    "Open-source engine: ", h("a", { href: "https://github.com/thanmayroobanathans/formula-1-prediction" }, "pitwall-f1"),
    ". Methodology and post-race scorecards are free on the public site. This app is independent and unaffiliated with Formula 1.")));
  if (S.stage === "race" && S.free.kind === "free") {
    // Final scorecard view: show the result table under the hero.
    const res = S.free.scorecard.result;
    $("main").insertBefore(h("section", { class: "sec" }, h("h3", {}, "Result"),
      h("div", { class: "tablewrap" }, h("table", {}, h("thead", {}, h("tr", {}, ["Pos", "Drv", "Grid", "Status"].map(x => h("th", { scope: "col" }, x)))),
        h("tbody", {}, res.map(r => h("tr", {}, h("td", {}, String(r.position)), h("td", { class: "drv" }, h("b", {}, r.code)), h("td", {}, String(r.grid ?? "–")), h("td", {}, r.status))))))), $("#scorecard"));
  }
}

async function purchase(p) {
  try {
    const out = await api.buy(p.id, S.gp);
    if (out === "demo") { await pick(S.gp, S.stage); toast("Demo pass on. Real purchases need the live backend."); return; }
    toast("Payment received. Unlocking…");
    for (let i = 0; i < 10; i++) { await new Promise(r => setTimeout(r, 1500)); await pick(S.gp, S.stage); if (S.paid) return; }
    toast("Still confirming. It unlocks as soon as the payment webhook lands.");
  } catch (e) { toast(e.message || "Payment did not complete"); }
}
async function signInFlow() {
  const email = prompt("Email for your sign-in link");
  if (!email) return;
  try { await api.signIn(email.trim()); toast("Check your inbox for the sign-in link."); } catch (e) { toast(e.message); }
}

async function boot() {
  theme();
  try {
    await api.init();
    [S.index, S.scorecards, S.products] = await Promise.all([api.loadIndex(), api.loadScorecards(), api.loadProducts()]);
    const params = new URLSearchParams(location.search);
    if (params.get("pass") === "1") api.setDemoPass(true);
    const g = S.index.gps.at(-1);
    await pick(params.get("gp") ?? g.gp_id, params.get("stage") ?? g.sessions.filter(s => s !== "race").at(-1));
    document.addEventListener("pw-auth", () => pick(S.gp, S.stage));
    // Demo only: let reviewers flip between free and pass views.
    if (!api.live()) document.addEventListener("keydown", e => { if (e.key === "p" && e.altKey) { api.setDemoPass(!api.demoHasPass()); pick(S.gp, S.stage); } });
  } catch (e) {
    $("#app").replaceChildren(h("p", { class: "wrap" }, "Could not load forecasts. ", String(e.message ?? e)));
  }
}
boot();
