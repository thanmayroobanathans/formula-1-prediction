"use strict";

const $ = (s) => document.querySelector(s);
const state = { mode: "all", selected: null };

function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
const fmt = {
  int: (n) => (n == null ? "–" : Number(n).toLocaleString()),
  age: (h) => (h == null ? "–" : h < 1 ? `${Math.round(h * 60)}m` : h < 48 ? `${h.toFixed(1)}h` : `${(h / 24).toFixed(1)}d`),
  pct: (x) => (x == null ? "–" : `${Math.round(x * 100)}%`),
};

async function api(path) {
  const token = sessionStorage.getItem("pitwall_token") || "";
  const res = await fetch(path, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
  if (res.status === 401) {
    $("#auth").hidden = false;
    $("#main").hidden = true;
    throw new Error("unauthorized");
  }
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res.json();
}

function pill(el, status) {
  const map = { ok: ["pill-ok", "compliant"], warning: ["pill-warn", "warnings"], violation: ["pill-bad", "violation"] };
  const [cls, label] = map[status] || ["pill-muted", status];
  el.className = `pill ${cls}`;
  el.textContent = label;
}

async function loadFreshness() {
  const d = await api("/api/freshness");
  $("#fresh-now").textContent = `now ${d.now.replace("T", " ").replace("+00:00", "Z")}`;
  $("#stages").innerHTML = Object.entries(d.stages)
    .map(([k, s]) => `<div class="stage"><b>${esc(k)}</b><span>${fmt.int(s.files)} files · ${fmt.age(s.age_hours)}</span>
      ${s.stale ? ' <span class="pill pill-warn">stale</span>' : ""}</div>`)
    .join("");
  if (!d.sources.length) return;
  $("#fresh-body").innerHTML = d.sources
    .map((s) => {
      const lic = s.license || {};
      const status = s.recent_errors.length
        ? `<span class="pill pill-bad" title="${esc(s.recent_errors.at(-1).error)}">errors</span>`
        : s.stale ? '<span class="pill pill-warn">stale</span>' : '<span class="pill pill-ok">fresh</span>';
      return `<tr>
        <td><b>${esc(s.source)}</b><div class="small">${esc(lic.source_name)}</div></td>
        <td class="mono">${esc(lic.license_type)}</td>
        <td class="num">${fmt.int(s.partitions)}</td>
        <td class="num">${fmt.int(s.rows)}</td>
        <td class="mono">${esc(s.latest_partition)}</td>
        <td class="num">${fmt.age(s.age_hours)}</td>
        <td>${status}</td></tr>`;
    })
    .join("");
}

async function loadCompliance() {
  const d = await api("/api/compliance");
  pill($("#comp-status"), d.status);
  pill($("#overall"), d.status);
  $("#comp-warnings").innerHTML = d.config_warnings.map((w) => `<li>${esc(w)}</li>`).join("");
  $("#comp-sources").innerHTML = d.sources.length
    ? d.sources
        .map((s) => {
          const cls = !s.valid ? "bad" : s.commercial_allowed ? "c" : "nc";
          const badge = !s.valid
            ? '<span class="pill pill-bad">invalid tag</span>'
            : s.commercial_allowed
              ? '<span class="pill pill-ok">commercial OK</span>'
              : '<span class="pill pill-warn">non-commercial</span>';
          return `<div class="src ${cls}">
            <h4>${esc(s.source_name)}</h4>
            <div class="lic">${esc(s.license_type)}${s.agreement_ref ? ` · ${esc(s.agreement_ref)}` : ""}</div>
            <div style="margin-top:8px">${badge}</div>
            <p>${esc(s.attribution_text)}</p>
            ${s.problems.map((p) => `<p style="color:var(--bad)">${esc(p)}</p>`).join("")}
          </div>`;
        })
        .join("")
    : '<p class="empty">No sources synced yet.</p>';
  if (d.exports.length) {
    $("#comp-exports").innerHTML = d.exports
      .map((e) => `<tr>
        <td>${esc(e.mode)}</td><td class="mono">${esc(e.file)}</td><td class="num">${fmt.int(e.rows)}</td>
        <td class="small">${esc(e.sources)}</td>
        <td>${e.commercial_allowed ? "yes" : "no"}</td>
        <td>${e.violation ? '<span class="pill pill-bad">violation</span>' : '<span class="pill pill-ok">pass</span>'}</td></tr>`)
      .join("");
  }
}

async function loadDiagIndex() {
  const rows = await api(`/api/diagnostics?mode=${state.mode}`);
  const body = $("#diag-index");
  if (!rows.length) {
    body.innerHTML = `<tr><td colspan="5" class="empty">Nothing cleaned in this mode. Run <code>pitwall-ingest clean${state.mode === "commercial" ? " --commercial-only" : ""}</code>.</td></tr>`;
    $("#diag-detail").innerHTML = '<p class="empty">Select a race.</p>';
    return;
  }
  body.innerHTML = rows
    .map((r) => `<tr data-k="${r.season}/${r.round}/${r.session}">
      <td class="mono">${r.season} R${String(r.round).padStart(2, "0")} ${esc(r.session)}</td>
      <td>${esc(r.lap_source || "—")}${r.skipped_sources ? ` <span class="pill pill-warn" title="sources excluded by licence">${r.skipped_sources} excl.</span>` : ""}</td>
      <td class="num">${fmt.int(r.laps_total)}</td>
      <td class="num">${r.laps_total ? r.clean_pct + "%" : "–"}</td>
      <td class="num">${fmt.pct(r.weather_coverage)}</td></tr>`)
    .join("");
  body.querySelectorAll("tr[data-k]").forEach((tr) => tr.addEventListener("click", () => selectRace(tr.dataset.k)));
  const first = state.selected && body.querySelector(`tr[data-k="${state.selected}"]`) ? state.selected : rows[0] && `${rows[0].season}/${rows[0].round}/${rows[0].session}`;
  if (first) selectRace(first);
}

const COMP_COLORS = { SOFT: "var(--c-soft)", MEDIUM: "var(--c-medium)", HARD: "var(--c-hard)" };

function traceSvg(trace) {
  const pts = trace.filter((p) => p.lap_time_s != null);
  if (!pts.length) return "";
  const W = 760, H = 220, P = { l: 44, r: 10, t: 10, b: 22 };
  const clean = pts.filter((p) => p.is_clean && p.normalized_s != null);
  const ys = (clean.length ? clean.map((p) => p.normalized_s) : pts.map((p) => p.lap_time_s)).sort((a, b) => a - b);
  const lo = ys[Math.floor(ys.length * 0.02)] - 0.5, hi = ys[Math.floor(ys.length * 0.98)] + 1.5;
  const maxLap = Math.max(...pts.map((p) => p.lap_number));
  const x = (l) => P.l + ((l - 1) / Math.max(1, maxLap - 1)) * (W - P.l - P.r);
  const y = (v) => P.t + (1 - (Math.min(Math.max(v, lo), hi) - lo) / (hi - lo)) * (H - P.t - P.b);
  let g = "";
  for (let i = 0; i <= 4; i++) {
    const v = lo + ((hi - lo) * i) / 4;
    g += `<line x1="${P.l}" x2="${W - P.r}" y1="${y(v)}" y2="${y(v)}" stroke="#262b33"/><text x="4" y="${y(v) + 3}">${v.toFixed(1)}</text>`;
  }
  const dots = pts
    .map((p) => {
      const v = p.is_clean && p.normalized_s != null ? p.normalized_s : p.lap_time_s;
      const c = p.is_clean ? COMP_COLORS[p.compound] || "var(--c-unknown)" : "#4a515c";
      return `<circle cx="${x(p.lap_number).toFixed(1)}" cy="${y(v).toFixed(1)}" r="${p.is_clean ? 2.1 : 1.6}" fill="${c}" opacity="${p.is_clean ? 0.85 : 0.6}"><title>${esc(p.driver)} L${p.lap_number} ${esc(p.exclusion_reason || "clean")}</title></circle>`;
    })
    .join("");
  return `<svg class="trace" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Lap time trace">${g}${dots}
    <text x="${W - P.r - 40}" y="${H - 6}">lap ${maxLap}</text><text x="${P.l}" y="${H - 6}">lap 1</text></svg>`;
}

async function selectRace(key) {
  state.selected = key;
  document.querySelectorAll("#diag-index tr").forEach((tr) => tr.classList.toggle("sel", tr.dataset.k === key));
  const [season, round, session] = key.split("/");
  const d = await api(`/api/diagnostics/${season}/${round}?session=${session}&mode=${state.mode}`);
  const counts = Object.entries(d.counts || {}).sort((a, b) => (a[0] === "clean" ? -1 : b[0] === "clean" ? 1 : b[1] - a[1]));
  const total = d.laps_total || 1;
  const bars = counts
    .map(([k, n]) => `<div class="bar"><span>${esc(k.replace(/_/g, " "))}</span>
      <div class="track"><div class="fill ${k === "clean" ? "clean" : ""}" style="width:${((100 * n) / total).toFixed(1)}%"></div></div>
      <span class="n">${n}</span></div>`)
    .join("");
  const deg = (d.degradation || [])
    .map((r) => `<tr><td><span class="chip" style="background:${COMP_COLORS[r.compound] || "var(--c-unknown)"}"></span>${esc(r.compound)}</td>
      <td class="num">${r.deg_s_per_lap == null ? "–" : (r.deg_s_per_lap * 1000).toFixed(0) + " ms"}</td><td class="num">${r.n_laps}</td></tr>`)
    .join("");
  const drivers = (d.per_driver || [])
    .slice()
    .sort((a, b) => a.clean_pct - b.clean_pct)
    .slice(0, 8)
    .map((r) => `<tr><td>${esc(r.driver)}</td><td class="num">${r.clean}/${r.laps}</td><td class="num">${r.clean_pct}%</td></tr>`)
    .join("");
  const skipped = (d.skipped_sources || [])
    .map((s) => `<li>${esc(s.table)}: ${esc(s.source)} (${esc(s.license)}) — ${esc(s.reason)}</li>`)
    .join("");
  $("#diag-detail").innerHTML = `
    <h4>${esc(season)} round ${esc(round)} · ${esc(session)}</h4>
    <div class="small">laps from <b>${esc(d.sources?.laps || "—")}</b> · results from <b>${esc(d.sources?.results || "—")}</b> · weather from <b>${esc(d.sources?.weather || "—")}</b></div>
    ${skipped ? `<ul class="warnings" style="margin-top:10px">${skipped}</ul>` : ""}
    ${d.note ? `<p class="empty">${esc(d.note)}</p>` : ""}
    ${d.lap_trace ? traceSvg(d.lap_trace) : ""}
    ${d.lap_trace ? `<div class="legend"><span><span class="chip" style="background:var(--c-soft)"></span>soft</span><span><span class="chip" style="background:var(--c-medium)"></span>medium</span><span><span class="chip" style="background:var(--c-hard)"></span>hard</span><span><span class="chip" style="background:var(--c-unknown)"></span>unknown</span><span><span class="chip" style="background:#4a515c"></span>excluded (raw time)</span></div>` : ""}
    <div class="cols">
      <div><h3>Why laps were excluded</h3><div class="bars">${bars || '<p class="empty">No laps.</p>'}</div></div>
      <div>
        <h3>Tyre degradation (fuel-corrected)</h3>
        <table><thead><tr><th>Compound</th><th class="num">per lap</th><th class="num">laps</th></tr></thead><tbody>${deg || '<tr><td colspan="3" class="empty">–</td></tr>'}</tbody></table>
        <h3>Lowest clean share</h3>
        <table><thead><tr><th>Driver</th><th class="num">clean</th><th class="num">%</th></tr></thead><tbody>${drivers || '<tr><td colspan="3" class="empty">–</td></tr>'}</tbody></table>
      </div>
    </div>`;
}

async function loadAll() {
  try {
    const meta = await api("/api/meta");
    $("#version").textContent = `v${meta.version}${meta.auth ? "" : " · no auth (localhost only)"}`;
    await Promise.all([loadFreshness(), loadCompliance(), loadDiagIndex()]);
  } catch (e) {
    if (e.message !== "unauthorized") console.error(e);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  $("#refresh").addEventListener("click", loadAll);
  $("#auth").addEventListener("submit", (ev) => {
    ev.preventDefault();
    sessionStorage.setItem("pitwall_token", $("#token").value);
    $("#auth").hidden = true;
    $("#main").hidden = false;
    loadAll();
  });
  document.querySelectorAll(".seg button").forEach((b) =>
    b.addEventListener("click", () => {
      document.querySelectorAll(".seg button").forEach((x) => x.classList.toggle("on", x === b));
      state.mode = b.dataset.mode;
      loadDiagIndex();
    }),
  );
  loadAll();
});
