/* pitwall-f1 race dashboard: a lap-by-lap replay of one race (data from docs/data/). */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  const state = { race: null, lap: 1, playing: false, timer: null, delay: 800, gapMode: "gap" };
  let byNum = {};

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const svgEl = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
  const pct = (p) => (p * 100).toFixed(p < 0.1 ? 1 : 0) + "%";
  const secs = (v) => (v == null ? "" : v < 60 ? "+" + v.toFixed(3) : "+" + Math.floor(v / 60) + ":" + (v % 60).toFixed(1).padStart(4, "0"));

  async function boot() {
    let list = [];
    try { list = (await (await fetch("../data/index.json", { cache: "no-store" })).json()).races || []; } catch (e) { list = []; }
    const sel = $("race");
    if (!list.length) { $("event").textContent = "No race data yet"; return; }
    for (const r of list) {
      const o = document.createElement("option");
      o.value = r.file; o.textContent = `${r.year} R${r.round} · ${r.event}`; sel.appendChild(o);
    }
    const want = new URLSearchParams(location.search).get("race");
    const pick = list.find((r) => r.file === `race-${want}.json`) || list[0];
    sel.value = pick.file;
    sel.addEventListener("change", () => load(sel.value));
    await load(pick.file);
  }

  async function load(file) {
    stop();
    const race = await (await fetch(`../data/${file}`, { cache: "no-store" })).json();
    state.race = race;
    byNum = Object.fromEntries(race.drivers.map((d) => [d.n, d]));
    const m = race.meta;
    $("event").textContent = `${m.year} ${m.event} GP`;
    $("sub").textContent = `${m.circuit} · ${m.date} · replay`;
    $("lapTotal").textContent = race.frames.length;
    const slider = $("lap"); slider.max = race.frames.length;
    history.replaceState(null, "", `?race=${m.year}-${String(m.round).padStart(2, "0")}`);
    drawCalls(); drawTrack(); drawGapLines(); drawTelemetry();
    setLap(race.frames.length);
  }

  function setLap(n) {
    const r = state.race; if (!r) return;
    state.lap = Math.max(1, Math.min(r.frames.length, n));
    $("lap").value = state.lap; $("lapNow").textContent = state.lap;
    const frame = r.frames[state.lap - 1];
    drawTower(frame); drawCars(frame); drawGapCursor(); drawRaceControl();
  }

  // ---------- timing tower ----------
  function drawTower(frame) {
    const ol = $("tower"); ol.innerHTML = "";
    for (const row of frame.order) {
      const d = byNum[row.n] || { code: row.n, colour: "#888" };
      const li = document.createElement("li");
      if (row.out) li.className = "out";
      const gap = row.out ? "OUT" : row.pos === 1 ? "LEADER" : secs(state.gapMode === "gap" ? row.gap : row.int);
      const sc = (row.sc || ["", "", ""]).map((c) => `<span class="${c}"></span>`).join("");
      li.innerHTML = `<span class="pos">${row.pos ?? "–"}</span>` +
        `<span class="drv"><i style="background:${esc(d.colour)}"></i>${esc(d.code)}</span>` +
        `<span class="gap">${esc(gap)}</span>` +
        `<span>${row.tyre ? `<span class="tyre t-${esc(row.tyre)}">${esc(row.tyre)}</span><span class="age">${row.age ?? ""}</span>` : ""}</span>` +
        `<span class="pit">${row.pits ?? ""}</span>` +
        `<span class="sec">${row.out ? "" : sc}</span>`;
      ol.appendChild(li);
    }
  }

  // ---------- model call ----------
  function drawCalls() {
    const r = state.race, box = $("calls"); box.innerHTML = "";
    const names = { pre: "PRE-WEEKEND", practice: "AFTER PRACTICE", quali: "AFTER QUALI" };
    const podium = r.result.slice(0, 3);
    for (const m of ["pre", "practice", "quali"]) {
      const c = r.calls[m];
      const col = document.createElement("div"); col.className = "col";
      col.innerHTML = `<div class="head">${names[m]}</div>` + (c ? c.top.slice(0, 3).map((t, i) =>
        `<div class="row ${podium[i] === t.code ? "hit" : ""}" style="border-left-color:${esc((Object.values(byNum).find((d) => d.code === t.code) || {}).colour || "transparent")}"><b>${esc(t.code)}</b><span>${pct(t.win)}</span></div>`).join("")
        : `<div class="row dim">no forecast</div>`);
      box.appendChild(col);
    }
    const res = document.createElement("div"); res.className = "col res";
    res.innerHTML = `<div class="head">RESULT</div>` + podium.map((code, i) =>
      `<div class="row" style="border-left-color:${esc((Object.values(byNum).find((d) => d.code === code) || {}).colour || "transparent")}"><b>${esc(code)}</b><span>P${i + 1}</span></div>`).join("");
    box.appendChild(res);
  }

  // ---------- track map ----------
  function drawTrack() {
    const svg = $("map"); svg.innerHTML = "";
    const pts = state.race.track.map((p) => p.join(",")).join(" ");
    svg.appendChild(svgEl("polyline", { points: pts, fill: "none", stroke: "#2c2c34", "stroke-width": 26, "stroke-linejoin": "round", "stroke-linecap": "round" }));
    svg.appendChild(svgEl("polyline", { points: pts, fill: "none", stroke: "#4a4a55", "stroke-width": 4, "stroke-linejoin": "round" }));
    const g = svgEl("g", { id: "cars" }); svg.appendChild(g);
  }
  function drawCars(frame) {
    const g = $("cars"); if (!g) return; g.innerHTML = "";
    const rows = frame.order.filter((r) => r.xy).sort((a, b) => (b.pos || 99) - (a.pos || 99));
    for (const row of rows) {
      const d = byNum[row.n] || { colour: "#888", code: row.n };
      g.appendChild(svgEl("circle", { cx: row.xy[0], cy: row.xy[1], r: row.pos === 1 ? 20 : 15, fill: d.colour, stroke: "#08080a", "stroke-width": 4 }));
      if (row.pos === 1) {
        const t = svgEl("text", { x: row.xy[0] + 26, y: row.xy[1] - 22, fill: "#fff", "font-size": 40, "font-family": "monospace", "font-weight": 700 });
        t.textContent = `P1 ${d.code}`; g.appendChild(t);
      }
    }
  }

  // ---------- gap chart ----------
  function gapSeries() {
    const r = state.race;
    const top = r.result.slice(0, 8);
    const codeToNum = Object.fromEntries(r.drivers.map((d) => [d.code, d.n]));
    return top.map((code) => {
      const n = codeToNum[code];
      return { code, colour: (byNum[n] || {}).colour || "#888",
        gaps: r.frames.map((f) => { const row = f.order.find((o) => o.n === n); return row && row.gap != null ? row.gap : null; }) };
    });
  }
  function drawGapLines() {
    const svg = $("gaps"); svg.innerHTML = "";
    const series = gapSeries(), laps = state.race.frames.length;
    const cap = Math.max(10, Math.min(60, Math.max(...series.flatMap((s) => s.gaps.filter((v) => v != null)))));
    state.gapScale = { laps, cap };
    for (let v = 0; v <= cap; v += cap > 30 ? 10 : 5) {
      const y = 10 + (v / cap) * 280;
      svg.appendChild(svgEl("line", { x1: 0, x2: 1000, y1: y, y2: y, stroke: "#1e1e24", "stroke-width": 1, "vector-effect": "non-scaling-stroke" }));
    }
    for (const s of series) {
      let d = "";
      s.gaps.forEach((v, i) => { if (v == null) return; const x = (i / Math.max(1, laps - 1)) * 1000, y = 10 + (Math.min(v, cap) / cap) * 280; d += (d ? "L" : "M") + x.toFixed(1) + "," + y.toFixed(1); });
      svg.appendChild(svgEl("path", { d, fill: "none", stroke: s.colour, "stroke-width": 2, "vector-effect": "non-scaling-stroke" }));
    }
    svg.appendChild(svgEl("line", { id: "gapCursor", x1: 0, x2: 0, y1: 0, y2: 300, stroke: "#fff", "stroke-width": 1, "vector-effect": "non-scaling-stroke", opacity: 0.6 }));
    $("gapLegend").innerHTML = series.map((s) => `<span><i style="background:${esc(s.colour)}"></i>${esc(s.code)}</span>`).join("") + `<span class="dim">0 at top · max ${cap}s</span>`;
  }
  function drawGapCursor() {
    const c = $("gapCursor"); if (!c) return;
    const x = ((state.lap - 1) / Math.max(1, state.gapScale.laps - 1)) * 1000;
    c.setAttribute("x1", x); c.setAttribute("x2", x);
  }

  // ---------- race control ----------
  function drawRaceControl() {
    const ol = $("rc"); ol.innerHTML = "";
    const shown = state.race.rc.filter((m) => m.lap == null || m.lap <= state.lap).slice(-40).reverse();
    for (const m of shown) {
      const li = document.createElement("li");
      const cls = String(m.flag || "").split(" ")[0].toUpperCase();
      li.innerHTML = `<span class="lap">${m.lap != null ? "L" + m.lap : ""}</span><span class="t">${esc(m.time)}</span><span class="${esc(cls)}">${esc(m.msg)}</span>`;
      ol.appendChild(li);
    }
  }

  // ---------- telemetry ----------
  function drawTelemetry() {
    const svg = $("tele"); svg.innerHTML = "";
    const t = state.race.telemetry || [];
    if (!t.length) { $("teleSub").textContent = "· not available"; return; }
    const maxD = Math.max(...t.map((s) => s.points[s.points.length - 1][0]));
    const bands = [ // [column, top, height, max]
      [1, 10, 160, 350, "SPEED km/h"], [2, 185, 80, 100, "THROTTLE %"], [3, 280, 30, 1, "BRAKE"], [4, 325, 85, 8, "GEAR"]];
    for (const [, top, h, , label] of bands) {
      svg.appendChild(svgEl("rect", { x: 0, y: top, width: 1000, height: h, fill: "#0d0d11" }));
      const tx = svgEl("text", { x: 6, y: top + 12, fill: "#8b8b96", "font-size": 11, "font-family": "monospace" }); tx.textContent = label; svg.appendChild(tx);
    }
    t.forEach((s, k) => {
      const colour = (Object.values(byNum).find((d) => d.code === s.code) || {}).colour || (k ? "#2fd46a" : "#ff2d20");
      for (const [col, top, h, max] of bands) {
        let d = "";
        for (const p of s.points) {
          const x = (p[0] / maxD) * 1000, y = top + h - (Math.min(p[col], max) / max) * h;
          d += (d ? "L" : "M") + x.toFixed(1) + "," + y.toFixed(1);
        }
        svg.appendChild(svgEl("path", { d, fill: "none", stroke: colour, "stroke-width": 1.6, "stroke-dasharray": k ? "5 3" : "", "vector-effect": "non-scaling-stroke" }));
      }
    });
    $("teleLegend").innerHTML = t.map((s, k) => `<span><i style="background:${esc((Object.values(byNum).find((d) => d.code === s.code) || {}).colour || "#888")}${k ? ";opacity:.7" : ""}"></i>${esc(s.code)} · lap ${s.lap} · ${Math.floor(s.time / 60)}:${(s.time % 60).toFixed(3).padStart(6, "0")}${k ? " (dashed)" : ""}</span>`).join("") + `<span class="dim">distance ${Math.round(maxD)} m</span>`;
  }

  // ---------- playback ----------
  function play() {
    if (!state.race) return;
    if (state.lap >= state.race.frames.length) setLap(1);
    state.playing = true; $("play").textContent = "❚❚";
    state.timer = setInterval(() => { if (state.lap >= state.race.frames.length) return stop(); setLap(state.lap + 1); }, state.delay);
  }
  function stop() { state.playing = false; clearInterval(state.timer); $("play").textContent = "▶"; }

  $("play").addEventListener("click", () => (state.playing ? stop() : play()));
  $("prev").addEventListener("click", () => { stop(); setLap(state.lap - 1); });
  $("next").addEventListener("click", () => { stop(); setLap(state.lap + 1); });
  $("lap").addEventListener("input", (e) => { stop(); setLap(+e.target.value); });
  $("gapHead").addEventListener("click", () => {
    state.gapMode = state.gapMode === "gap" ? "int" : "gap";
    $("gapHead").textContent = state.gapMode === "gap" ? "GAP ▾" : "INT ▾";
    setLap(state.lap);
  });
  document.querySelectorAll(".speeds button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll(".speeds button").forEach((x) => x.classList.remove("on"));
    b.classList.add("on"); state.delay = +b.dataset.speed;
    if (state.playing) { stop(); play(); }
  }));
  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "SELECT") return;
    if (e.key === " ") { e.preventDefault(); state.playing ? stop() : play(); }
    if (e.key === "ArrowLeft") { stop(); setLap(state.lap - 1); }
    if (e.key === "ArrowRight") { stop(); setLap(state.lap + 1); }
  });
  boot();
})();
