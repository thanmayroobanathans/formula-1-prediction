/* pitwall-f1 briefing. Reads ../data/briefing.json (+ ../data/race-*.json for diagnostics).
   Every number is shown with what it does NOT know. No external libraries. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const MOMENTS = ["pre", "practice", "quali"];
  const LABEL = { pre: "PRE", practice: "PRACTICE", quali: "QUALI" };
  const S = { data: null, race: null, stage: "quali", model: "official", sort: { key: "win", dir: -1 },
    raceFile: null, fuel: 0.035, whyCode: null, snapshot: false };

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const p1 = (v) => (v == null || isNaN(v) ? "—" : (v * 100).toFixed(1));
  const f4 = (v) => (v == null || isNaN(v) ? "—" : Number(v).toFixed(4));
  const sgn = (v, d = 1) => (v == null || isNaN(v) ? "—" : (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(d));
  const mcErr = (p, n) => 1.96 * Math.sqrt(Math.max(p * (1 - p), 0) / n);

  // ---------- loading ----------
  async function boot() {
    let data = null;
    try { data = await (await fetch("../data/briefing.json", { cache: "no-store" })).json(); } catch (e) { data = null; }
    if (!data || !data.records) { data = window.PITWALL_SNAPSHOT || null; S.snapshot = true; }
    if (!data) { $("tags").innerHTML = `<span class="tag bad">NO DATA LOADED</span>`; return; }
    useData(data);
  }
  function useData(data) {
    S.data = data;
    $("sample").hidden = !S.snapshot;
    if (S.snapshot) $("sample").textContent = `SNAPSHOT OF ${data.generated || "?"} — LIVE FILES NOT LOADED. NUMBERS MAY BE OUT OF DATE.`;
    const races = [...new Set(data.records.map((r) => `${r.year}-${String(r.round).padStart(2, "0")}`))].sort().reverse();
    const sel = $("race"); sel.innerHTML = "";
    for (const key of races) {
      const r = data.records.find((x) => `${x.year}-${String(x.round).padStart(2, "0")}` === key);
      const o = document.createElement("option"); o.value = key; o.textContent = `${r.year} R${r.round} ${r.event}`; sel.appendChild(o);
    }
    const want = new URLSearchParams(location.search).get("race");
    S.race = races.includes(want) ? want : races[0];
    sel.value = S.race;
    const have = officialFor(S.race);
    S.stage = MOMENTS.slice().reverse().find((m) => have[m]) || "quali";
    loadRaceFile();
    render();
  }
  async function loadRaceFile() {
    S.raceFile = null;
    try { S.raceFile = await (await fetch(`../data/race-${S.race}.json`, { cache: "no-store" })).json(); } catch (e) { S.raceFile = null; }
    renderEvolution(); renderDiagnostics(); renderMatrix();
  }

  const raceKey = (r) => `${r.year}-${String(r.round).padStart(2, "0")}`;
  function officialFor(key) {
    const out = {};
    for (const r of S.data.records) if (raceKey(r) === key && !r.tag) out[r.moment] = r;
    return out;
  }
  function extrasFor(key, moment) { return S.data.records.filter((r) => raceKey(r) === key && r.tag && r.moment === moment); }

  // ---------- status tags ----------
  function renderTags(rec) {
    const d = S.data, tags = [];
    const o = d.optimiser || {};
    if (o.absent) tags.push(["warn", "U1 OPTIMISER: NO CHECKPOINT"]);
    else tags.push([o.gate_passed ? "ok" : "bad", `U1 GATE: ${o.gate_passed ? "PASSED (EXIT 0)" : `FAILED (EXIT ${o.exit}) — DO NOT DEPLOY`} · ${o.done}/${o.space} TRIALS`]);
    const fc = d.final_config || {};
    if (!fc.absent) tags.push(["", `LIVE: PRE ${fc.moments.pre} · PRAC ${fc.moments.practice} · QUALI ${fc.moments.quali}`]);
    tags.push(fc.final_run ? ["warn", `FINAL 2026 RUN: DONE ${String(fc.final_run.timestamp || "").slice(0, 10)}${fc.final_run.rerun ? " (RE-RUN)" : ""}`]
      : ["", "FINAL 2026 RUN: LOCKED UNTIL AFTER THE SEASON"]);
    const mk = d.market || {};
    tags.push(mk.absent || !mk.races ? ["warn", "MARKET BENCHMARK: NO DATA"] : ["", `MARKET BENCHMARK: ${mk.races} RACES (2025) · NO PRICES FOR THIS RACE`]);
    if (rec) {
      const penaltyNote = (rec.notes || []).find((n) => /penalt/i.test(n));
      if (rec.moment === "quali") tags.push(penaltyNote && /NOT parsed/i.test(penaltyNote) ? ["warn", "GRID PENALTIES: NOT PARSED"]
        : penaltyNote ? ["", "GRID PENALTIES: PARSED — SEE NOTES"] : ["", "GRID PENALTIES: NONE FOUND"]);
      for (const [k, v] of Object.entries(rec.availability || {})) if (v === 0 && k.startsWith("has_")) tags.push(["warn", `MISSING: ${k.slice(4).toUpperCase()}`]);
      for (const w of rec.warnings || []) tags.push(["warn", `WARNING: ${w.slice(0, 80)}`]);
      const sum = (k) => rec.drivers.reduce((a, x) => a + (Number(x[k]) || 0), 0);
      const nan = rec.drivers.filter((x) => ["win", "podium", "points", "dnf"].some((k) => x[k] == null || isNaN(x[k]))).length;
      const sw = sum("win"), sp = sum("podium"), st = sum("points");
      const ok = Math.abs(sw - 1) < 1e-3 && Math.abs(sp - 3) < 3e-3 && Math.abs(st - 10) < 1e-2 && !nan;
      tags.push([ok ? "ok" : "bad", `ΣWIN ${sw.toFixed(3)} · ΣPODIUM ${sp.toFixed(3)} · ΣTOP10 ${st.toFixed(2)} · NaN ${nan} · DRIVERS ${rec.drivers.length}`]);
    }
    tags.push(["warn", `INTERVALS: MC SAMPLING ONLY (n=${(d.n_sims || 20000).toLocaleString()}) — MODEL UNCERTAINTY NOT ESTIMATED`]);
    $("tags").innerHTML = tags.map(([c, t]) => `<span class="tag ${c}">${esc(t)}</span>`).join("");
  }

  // ---------- matrix ----------
  function currentRows() {
    const off = officialFor(S.race), rec = off[S.stage];
    if (!rec) return { rec: null, rows: [] };
    const src = S.model === "b0" ? rec.b0 : rec.drivers;
    const prevStage = MOMENTS[MOMENTS.indexOf(S.stage) - 1];
    const prev = prevStage && off[prevStage] ? Object.fromEntries((S.model === "b0" ? off[prevStage].b0 : off[prevStage].drivers).map((x) => [x.code, x])) : null;
    const b0 = Object.fromEntries(rec.b0.map((x) => [x.code, x]));
    const officialIsB0 = (rec.models || []).length === 1 && rec.models[0].startsWith("B0");
    const result = S.raceFile ? Object.fromEntries(S.raceFile.result.map((c, i) => [c, i + 1])) : null;
    const rows = src.map((x) => ({ ...x, dStage: prev && prev[x.code] ? x.win - prev[x.code].win : null,
      dB0: S.model === "b0" || officialIsB0 ? null : (b0[x.code] ? x.win - b0[x.code].win : null),
      sameAsB0: S.model !== "b0" && officialIsB0,
      err: mcErr(x.win, S.data.n_sims || 20000), result: result ? result[x.code] ?? null : null }));
    return { rec, rows };
  }
  function renderMatrix() {
    const { rec, rows } = currentRows();
    renderTags(rec);
    const t = $("matrix");
    if (!rec) { t.innerHTML = `<tr><td class="empty">NO ${LABEL[S.stage]} RECORD FOR THIS RACE.</td></tr>`; $("meta").textContent = ""; return; }
    const k = S.sort.key, dir = S.sort.dir;
    rows.sort((a, b) => ((a[k] ?? -1e9) > (b[k] ?? -1e9) ? 1 : -1) * dir);
    const topCode = [...rows].sort((a, b) => b.win - a.win)[0]?.code;
    const cols = [["#", null], ["DRV", "code"], ["TEAM", "team"], ["WIN / PODIUM / TOP10", "win"], ["WIN %", "win"], ["±MC", null],
      ["Δ STAGE", "dStage"], ["Δ B0", "dB0"], ["PODIUM %", "podium"], ["TOP10 %", "points"], ["DNF %", "dnf"], ["EXP POS", "exp"], ["RESULT", "result"]];
    const head = `<tr>${cols.map(([n, key]) => `<th class="${["code", "team"].includes(key) || !key ? "" : "num"} ${key === k ? "sorted" : ""}" ${key ? `data-sort="${key}"` : ""}>${n}${key === k ? (dir < 0 ? " ▾" : " ▴") : ""}</th>`).join("")}</tr>`;
    const body = rows.map((x, i) => `<tr class="${x.code === topCode ? "top" : ""}">
      <td class="num dim">${i + 1}</td><td class="code">${esc(x.code)}</td><td class="dim">${esc(x.team)}</td>
      <td><div class="pbar"><i class="pt" style="width:${(x.points * 100).toFixed(1)}%"></i><i class="pd" style="width:${(x.podium * 100).toFixed(1)}%"></i><i class="wn" style="width:${(x.win * 100).toFixed(1)}%"></i></div></td>
      <td class="num">${p1(x.win)}</td><td class="num dim">±${(x.err * 100).toFixed(2)}</td>
      <td class="num ${x.dStage != null && Math.abs(x.dStage) >= 0.05 ? "red" : "dim"}">${x.dStage == null ? "—" : sgn(x.dStage * 100)}</td>
      <td class="num ${x.dB0 != null ? "cyan" : "dim"}">${x.sameAsB0 ? "= B0" : x.dB0 == null ? "—" : sgn(x.dB0 * 100)}</td>
      <td class="num">${p1(x.podium)}</td><td class="num">${p1(x.points)}</td>
      <td class="num"><span class="dnf" style="width:${Math.round(x.dnf * 60)}px"></span> ${p1(x.dnf)}</td>
      <td class="num">${x.exp == null ? "—" : Number(x.exp).toFixed(1)}</td>
      <td class="num ${x.result === 1 ? "red" : ""}">${x.result == null ? (S.raceFile ? "DNF/—" : "—") : "P" + x.result}</td></tr>`).join("");
    t.innerHTML = head + body;
    t.querySelectorAll("th[data-sort]").forEach((th) => th.addEventListener("click", () => {
      const key = th.dataset.sort; S.sort = { key, dir: S.sort.key === key ? -S.sort.dir : (key === "code" || key === "team" || key === "exp" || key === "result" ? 1 : -1) }; renderMatrix();
    }));
    const model = S.model === "b0" ? "B0 grid slot (baseline stored in the same record)" : rec.models.join(" + ");
    $("matrixSub").textContent = `${LABEL[S.stage]} · ${model}`;
    const extras = extrasFor(S.race, S.stage).map((r) => `extra record '${r.tag}' (${r.models.join("+")})`).join("; ");
    $("meta").textContent = `RECORD ${rec.stem} · MADE ${String(rec.created).slice(0, 16)} UTC · RACE ${rec.race_date} · GIT ${rec.git} · CONFIG ${rec.config_hash} · v${rec.version}` +
      (rec.notes?.length ? ` · NOTE: ${rec.notes.join(" | ")}` : "") + (extras ? ` · ALSO: ${extras}` : "");
  }

  // ---------- evolution ----------
  function renderEvolution() {
    const off = officialFor(S.race), t = $("evolution");
    const base = off.quali || off.practice || off.pre; if (!base) { t.innerHTML = ""; return; }
    const res = S.raceFile ? Object.fromEntries(S.raceFile.result.map((c, i) => [c, i + 1])) : null;
    const top = [...base.drivers].sort((a, b) => b.win - a.win).slice(0, 12).map((x) => x.code);
    if (res) for (const c of S.raceFile.result.slice(0, 3)) if (!top.includes(c)) top.push(c);
    const get = (m, c) => off[m] ? (off[m].drivers.find((x) => x.code === c) || {}).win : null;
    t.innerHTML = `<tr><th>DRV</th>${MOMENTS.map((m) => `<th class="num">${LABEL[m]}</th>`).join("")}<th class="num">Δ PRE→QUALI</th><th class="num">RESULT</th></tr>` +
      top.map((c) => { const a = get("pre", c), b = get("quali", c);
        return `<tr><td class="code">${esc(c)}</td>${MOMENTS.map((m) => `<td class="num ${m === S.stage ? "" : "dim"}">${p1(get(m, c))}</td>`).join("")}
        <td class="num ${a != null && b != null && Math.abs(b - a) >= 0.1 ? "red" : "dim"}">${a != null && b != null ? sgn((b - a) * 100) : "—"}</td>
        <td class="num ${res && res[c] === 1 ? "red" : ""}">${res ? (res[c] ? "P" + res[c] : "—") : "—"}</td></tr>`; }).join("");
  }

  // ---------- why ----------
  function renderWhy() {
    const off = officialFor(S.race), rec = off[S.stage], box = $("why"), sel = $("whyDriver");
    const f = rec ? S.data.factors[rec.stem] : null;
    if (!f) {
      sel.hidden = true; $("whySub").textContent = "";
      box.innerHTML = `<div class="empty">NO FACTOR DATA FOR ${rec ? rec.stem : "THIS STAGE"}. Saved only when the race report is built (docs/data/why-&lt;stem&gt;.json). Not estimated here.</div>`;
      return;
    }
    sel.hidden = false;
    if (!f.drivers.some((d) => d.code === S.whyCode)) S.whyCode = f.drivers[0].code;
    sel.innerHTML = f.drivers.map((d) => `<option ${d.code === S.whyCode ? "selected" : ""}>${esc(d.code)}</option>`).join("");
    $("whySub").textContent = `${f.model} · ${f.basis} · explanatory model, not the live one`;
    const d = f.drivers.find((x) => x.code === S.whyCode);
    const items = f.features.map((n, i) => [n, d.parts[i]]).concat([["all other factors", d.other]]);
    const W = 640, rowH = 18, left = 210, right = 70, H = (items.length + 1) * rowH + 24;
    let run = 0; const ends = items.map(([, v]) => { const s = run; run += v; return [s, run]; });
    const lo = Math.min(0, ...ends.flat(), d.total), hi = Math.max(0, ...ends.flat(), d.total);
    const x = (v) => left + ((v - lo) / ((hi - lo) || 1)) * (W - left - right);
    let svg = `<svg class="wf" viewBox="0 0 ${W} ${H}" role="img" aria-label="Factor waterfall for ${esc(d.code)}">`;
    svg += `<line class="axis" x1="${x(0)}" x2="${x(0)}" y1="4" y2="${H - 16}"/>`;
    items.forEach(([n, v], i) => {
      const [s, e] = ends[i], y = 8 + i * rowH;
      svg += `<text class="lbl" x="4" y="${y + 11}">${esc(n.slice(0, 30))}</text>`;
      svg += `<rect class="${v >= 0 ? "pos" : "neg"}" x="${Math.min(x(s), x(e))}" y="${y + 2}" width="${Math.max(1, Math.abs(x(e) - x(s)))}" height="${rowH - 6}"/>`;
      svg += `<text x="${W - right + 6}" y="${y + 11}">${sgn(v, 3)}</text>`;
      if (i < items.length - 1) svg += `<line class="conn" x1="${x(e)}" x2="${x(e)}" y1="${y + rowH - 4}" y2="${y + rowH + 2}"/>`;
    });
    const y = 8 + items.length * rowH;
    svg += `<text class="lbl" x="4" y="${y + 11}">TOTAL vs field average</text><rect class="tot" x="${Math.min(x(0), x(d.total))}" y="${y + 2}" width="${Math.max(1, Math.abs(x(d.total) - x(0)))}" height="${rowH - 6}"/><text x="${W - right + 6}" y="${y + 11}">${sgn(d.total, 3)}</text>`;
    const check = items.reduce((a, [, v]) => a + v, 0);
    svg += `<text class="lbl" x="4" y="${H - 2}">Σ parts ${sgn(check, 4)} = total ${sgn(d.total, 4)} ${Math.abs(check - d.total) < 1e-3 ? "· RECONCILED" : "· DOES NOT RECONCILE"}</text></svg>`;
    box.innerHTML = svg;
  }

  // ---------- audit ----------
  function renderAudit() {
    const d = S.data, v = d.validation || {}, o = d.optimiser || {}, fc = d.final_config || {}, mk = d.market || {};
    let html = "";
    const live = fc.moments || {};
    html += `<table><tr><th>MODEL</th><th class="num">WF 24–25</th><th class="num">× B0</th><th class="num">WF 2025</th><th class="num">CV MED [P5–P95]</th><th>GATE</th></tr>`;
    const gates = Object.fromEntries((v.gates || []).filter((g) => g.moment === S.stage).map((g) => [g.candidate, g]));
    const rows = (v.moments || {})[S.stage] || [];
    const b0 = rows.find((r) => r.model.startsWith("B0"));
    for (const r of rows) {
      const isLive = (live[S.stage] || []).includes(r.model), g = gates[r.model];
      html += `<tr class="${isLive ? "live" : ""}"><td>${esc(r.model)}</td><td class="num">${f4(r.wf_2024_25)}</td>
        <td class="num ${b0 && r.wf_2024_25 < b0.wf_2024_25 ? "" : "dim"}">${b0 ? (b0.wf_2024_25 / r.wf_2024_25).toFixed(3) + "×" : "—"}</td>
        <td class="num">${f4(r.wf_2025)}</td><td class="num">${f4(r.cpcv_median)} <span class="dim">[${f4(r.cpcv_p5)}–${f4(r.cpcv_p95)}]</span></td>
        <td class="${g ? (g.gate === "PASS" ? "green" : "red") : "dim"}">${r.model.startsWith("B0") ? "BASELINE" : g ? `${g.gate.toUpperCase()} · ${g.trials} trial${g.trials > 1 ? "s" : ""}` : "—"}</td></tr>`;
    }
    html += `</table><div class="legend"><span>● = live at ${LABEL[S.stage]} (final_config.json)</span><span>win log loss, lower is better · WF = walk-forward · CV = CPCV 2018–25, 7 paths</span></div>`;
    if (!o.absent && o.best && o.best.moments && o.best.moments[S.stage]) {
      const m = o.best.moments[S.stage];
      const line = (name, c) => c ? `<tr><td>${name}</td><td class="num">${f4(c.model)}</td><td class="num cyan">${f4(c.grid)}</td><td class="num">[${sgn(c.ci_low, 4)}, ${sgn(c.ci_high, 4)}]</td><td class="num">${c.dm_p_better == null ? "—" : c.dm_p_better.toFixed(3)}</td><td class="${c.ci_high < 0 && c.dm_p_better < 0.05 ? "green" : "red"}">${c.ci_high < 0 && c.dm_p_better < 0.05 ? "PASS" : "FAIL"}</td></tr>` : "";
      html += `<h2 style="margin-top:10px">U1 best candidate ${esc(o.best.id || "")} <span class="dim">2024–25 walk-forward vs B0 · ${LABEL[S.stage]}</span></h2>
        <table><tr><th>METRIC</th><th class="num">U1</th><th class="num">B0</th><th class="num">95% CI Δ</th><th class="num">DM p</th><th>CHECK</th></tr>
        ${line("win log loss", m.win_logloss)}${line("win Brier", m.win_brier)}${line("podium log loss", m.podium_logloss)}${line("podium Brier", m.podium_brier)}</table>
        <div class="legend"><span>CV median: ${m.cpcv_median == null ? "NOT RUN — failed walk-forward first" : f4(m.cpcv_median)}</span><span>${(m.why || []).length ? "FAILING: " + esc(m.why.join(" · ")) : "no failing checks at this stage"}</span></div>`;
    }
    const mrows = (mk.rows || []).filter((r) => r.moment === S.stage);
    if (mrows.length) {
      html += `<h2 style="margin-top:10px">Vs market <span class="dim">Polymarket, ${mk.races} races of 2025, de-vigged</span></h2><table><tr><th>MODEL</th><th class="num">ENGINE</th><th class="num">MARKET</th><th class="num">95% CI Δ</th><th class="num">DM p</th></tr>` +
        mrows.map((r) => `<tr><td>${esc(r.model)}</td><td class="num">${f4(r.engine)}</td><td class="num">${f4(r.market)}</td><td class="num">[${sgn(r.ci_low, 4)}, ${sgn(r.ci_high, 4)}]</td><td class="num">${r.dm_p == null ? "—" : r.dm_p.toFixed(3)}</td></tr>`).join("") + `</table>`;
    } else html += `<div class="empty">MARKET BENCHMARK: NO DATA FOR ${LABEL[S.stage]}.</div>`;
    $("audit").innerHTML = html;
  }

  // ---------- diagnostics (computed here from the race file) ----------
  function theilSen(xs, ys) {
    const s = [];
    for (let i = 0; i < xs.length; i++) for (let j = i + 1; j < xs.length; j++) if (xs[j] !== xs[i]) s.push((ys[j] - ys[i]) / (xs[j] - xs[i]));
    s.sort((a, b) => a - b); return s.length ? s[Math.floor(s.length / 2)] : null;
  }
  const median = (a) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.floor(s.length / 2)] : null; };
  function cleanLaps(rf) {
    const laps = {}, counts = { total: 0, lap1: 0, pit: 0, neutral: 0, outlier: 0, clean: 0 };
    const fieldMed = rf.frames.map((f) => median(f.order.filter((r) => r.lt).map((r) => r.lt)));
    const ref = median(fieldMed.filter((v) => v));
    const neutral = new Set(fieldMed.map((m, i) => (m && m > 1.1 * ref ? i + 1 : null)).filter(Boolean));
    for (const f of rf.frames) for (const r of f.order) {
      if (!r.lt) continue; counts.total++;
      const L = laps[r.n] || (laps[r.n] = []);
      L.push({ lap: f.lap, lt: r.lt, age: r.age, stint: r.pits, tyre: r.tyre });
    }
    const out = {};
    for (const [n, L] of Object.entries(laps)) {
      const keep = [];
      L.forEach((x, i) => {
        const prev = L[i - 1], next = L[i + 1];
        if (x.lap === 1) return counts.lap1++;
        if ((prev && prev.stint !== x.stint) || (next && next.stint !== x.stint)) return counts.pit++;
        if (neutral.has(x.lap) || neutral.has(x.lap - 1)) return counts.neutral++;
        keep.push(x);
      });
      const byStint = {};
      for (const x of keep) (byStint[x.stint] = byStint[x.stint] || []).push(x);
      const final = [];
      for (const st of Object.values(byStint)) {
        if (st.length < 4) { final.push(...st); continue; }
        const slope = theilSen(st.map((x) => x.lap), st.map((x) => x.lt)) || 0;
        const res = st.map((x) => x.lt - slope * x.lap), mres = median(res);
        const mad = Math.max(median(res.map((r) => Math.abs(r - mres))) * 1.4826, 0.05);
        st.forEach((x, i) => (res[i] - mres > 3.5 * mad ? counts.outlier++ : final.push(x)));
      }
      counts.clean += final.length; out[n] = final;
    }
    return { laps: out, counts, neutral: [...neutral] };
  }
  function pace(clean, fuel) {
    const rows = [];
    for (const [n, L] of Object.entries(clean)) {
      if (L.length < 6) continue;
      const corr = L.map((x) => x.lt + fuel * (x.lap - 1));
      const byStint = {}; L.forEach((x, i) => (byStint[x.stint] = byStint[x.stint] || []).push([x.age, corr[i]]));
      let w = 0, deg = 0;
      for (const st of Object.values(byStint)) if (st.length >= 6) { const s = theilSen(st.map((p) => p[0]), st.map((p) => p[1])); if (s != null) { deg += s * st.length; w += st.length; } }
      rows.push({ n: +n, pace: median(corr), deg: w ? deg / w : null, laps: L.length });
    }
    return rows.sort((a, b) => a.pace - b.pace);
  }
  function spearman(a, b) {
    const ra = Object.fromEntries(a.map((r, i) => [r.n, i])), rb = Object.fromEntries(b.map((r, i) => [r.n, i]));
    const ns = a.map((r) => r.n).filter((n) => n in rb), m = ns.length; if (m < 3) return null;
    return 1 - (6 * ns.reduce((s, n) => s + (ra[n] - rb[n]) ** 2, 0)) / (m * (m * m - 1));
  }
  function renderDiagnostics() {
    const rf = S.raceFile, body = $("diagBody");
    if (!rf) { $("diagSub").textContent = ""; body.innerHTML = `<div class="empty">NO LAP DATA FOR ${esc(S.race)} (docs/data/race-${esc(S.race)}.json not built yet).</div>`; return; }
    const { laps, counts, neutral } = cleanLaps(rf);
    const codes = Object.fromEntries(rf.drivers.map((d) => [d.n, d.code]));
    const now = pace(laps, S.fuel), ref = pace(laps, 0.035), rho = spearman(now, ref);
    $("diagSub").textContent = `${rf.meta.year} ${rf.meta.event} · ${rf.meta.laps} laps · computed in the browser from OpenF1 lap times`;
    const tags = [["", `LAPS ${counts.total}`], ["", `LAP 1 ${counts.lap1}`], ["", `PIT IN/OUT ${counts.pit}`],
      [counts.neutral ? "warn" : "", `NEUTRALISED ${counts.neutral}${neutral.length ? " (laps " + neutral.join(",") + " +1)" : ""}`],
      [counts.outlier ? "warn" : "", `SLOW OUTLIERS ${counts.outlier}`], ["ok", `CLEAN ${counts.clean}`],
      ["warn", "FUEL & TYRE AGE ARE COLLINEAR WITHIN A STINT: FUEL SLOPE ASSUMED, NOT FITTED"],
      [rho != null && rho < 0.95 ? "bad" : "", `PACE ORDER vs 0.035 s/lap: ρ ${rho == null ? "—" : rho.toFixed(3)}`]];
    body.innerHTML = `<div class="tags" style="padding:0 0 6px;border:0">${tags.map(([c, t]) => `<span class="tag ${c}">${esc(t)}</span>`).join("")}</div>
      <label>FUEL EFFECT <input id="fuel" type="range" min="0" max="0.1" step="0.005" value="${S.fuel}"> <b>${S.fuel.toFixed(3)} s/lap</b> <span class="dim">(reference 0.035)</span></label>
      <div class="scroll"><table><tr><th>#</th><th>DRV</th><th class="num">FUEL-CORR PACE s</th><th class="num">Δ LEADER</th><th class="num">DEG s/lap</th><th class="num">RANK @0.035</th><th class="num">CLEAN LAPS</th></tr>
      ${now.map((r, i) => { const j = ref.findIndex((x) => x.n === r.n); return `<tr class="${i === 0 ? "top" : ""}"><td class="num dim">${i + 1}</td><td class="code">${esc(codes[r.n])}</td><td class="num">${r.pace.toFixed(3)}</td><td class="num">${i ? "+" + (r.pace - now[0].pace).toFixed(3) : "—"}</td><td class="num ${r.deg != null && r.deg > 0.1 ? "amber" : ""}">${r.deg == null ? "—" : sgn(r.deg, 3)}</td><td class="num ${j !== i ? "red" : "dim"}">${j + 1}</td><td class="num dim">${r.laps}</td></tr>`; }).join("")}</table></div>
      <div class="legend"><span>Cleaning: lap 1, in/out laps, laps where the field median is &gt;110% of normal (+ the lap after), slow outliers &gt;3.5 MAD after removing the stint trend. Degradation = Theil–Sen slope vs tyre age, stints of ≥6 clean laps.</span></div>`;
    $("fuel").addEventListener("input", (e) => { S.fuel = +e.target.value; renderDiagnostics(); });
  }

  // ---------- controls ----------
  function render() {
    document.querySelectorAll("#stages button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.stage === S.stage)));
    document.querySelectorAll("#models button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.model === S.model)));
    history.replaceState(null, "", `?race=${S.race}`);
    renderMatrix(); renderEvolution(); renderWhy(); renderAudit();
  }
  const setStage = (m) => { S.stage = m; render(); };
  const setModel = (m) => { S.model = m; render(); };
  document.querySelectorAll("#stages button").forEach((b) => b.addEventListener("click", () => setStage(b.dataset.stage)));
  document.querySelectorAll("#models button").forEach((b) => b.addEventListener("click", () => !b.disabled && setModel(b.dataset.model)));
  $("race").addEventListener("change", (e) => { S.race = e.target.value; loadRaceFile(); render(); });
  $("whyDriver").addEventListener("change", (e) => { S.whyCode = e.target.value; renderWhy(); });
  const toggleTheme = () => {
    const paper = document.documentElement.dataset.theme !== "paper";
    document.documentElement.dataset.theme = paper ? "paper" : "";
    $("theme").innerHTML = `<span class="key">T</span>${paper ? "PIT-WALL" : "PAPER"}`;
    try { localStorage.setItem("pitwall-theme", paper ? "paper" : ""); } catch (e) { /* storage off */ }
  };
  $("theme").addEventListener("click", toggleTheme);
  try { if (localStorage.getItem("pitwall-theme") === "paper") toggleTheme(); } catch (e) { /* storage off */ }
  $("print").addEventListener("click", () => window.print());
  $("diag").addEventListener("click", () => { $("engine").open = true; $("diagnostics").scrollIntoView({ behavior: "smooth" }); });
  document.addEventListener("keydown", (e) => {
    if (["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName) || e.metaKey || e.ctrlKey || e.altKey) return;
    const k = e.key.toLowerCase();
    if (k === "1") setStage("pre"); else if (k === "2") setStage("practice"); else if (k === "3") setStage("quali");
    else if (k === "o") setModel("official"); else if (k === "b") setModel("b0");
    else if (k === "d") { $("engine").open = true; $("diagnostics").scrollIntoView({ behavior: "smooth" }); }
    else if (k === "t") toggleTheme(); else if (k === "p") window.print();
  });
  // drag and drop a briefing.json or one prediction record
  document.addEventListener("dragover", (e) => { e.preventDefault(); document.body.classList.add("drop"); });
  document.addEventListener("dragleave", () => document.body.classList.remove("drop"));
  document.addEventListener("drop", async (e) => {
    e.preventDefault(); document.body.classList.remove("drop");
    const file = e.dataTransfer.files[0]; if (!file) return;
    try {
      const obj = JSON.parse(await file.text());
      if (obj.records) { S.snapshot = false; useData(obj); return; }
      if (obj.drivers && obj.moment) {
        const rows = (ds) => (ds || []).map((d) => ({ code: d.Driver, id: d.DriverId, team: d.TeamId, win: d.P_win, podium: d.P_podium, points: d.P_points, dnf: d.P_dnf, exp: d.ExpectedPosition }));
        const rec = { stem: file.name.replace(/\.json$/, ""), year: obj.year, round: obj.round, event: obj.event + " (dropped file)", moment: obj.moment, tag: null,
          created: obj.created_utc, race_date: obj.race_date, git: obj.git, config_hash: obj.config_hash, version: obj.version,
          models: (obj.pipeline?.moment?.models) || [], note: obj.pipeline?.note || "", availability: obj.availability || {}, warnings: obj.warnings || [], notes: obj.notes || [],
          drivers: rows(obj.drivers), b0: rows(obj.baseline?.drivers) };
        const base = S.data || { records: [], factors: {}, validation: {}, optimiser: { absent: true }, final_config: { absent: true }, market: { absent: true }, n_sims: 20000 };
        useData({ ...base, records: [...base.records.filter((r) => r.stem !== rec.stem), rec] });
      } else alert("Not a pitwall-f1 briefing.json or prediction record.");
    } catch (err) { alert("Could not read that file: " + err.message); }
  });
  boot();
})();
