import type { Compound } from "./sim";
import type { SimInput, SimResult } from "./sim";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const NAMES: Record<Compound, string> = { S: "Soft", M: "Medium", H: "Hard", W: "Full wet" };

export function initSimulator(): void {
  const form = $<HTMLFormElement>("sim-form");
  const stops = $<HTMLSelectElement>("sim-stops"), lapsSel = $<HTMLSelectElement>("sim-laps");
  const stintsBox = $("stints"), canvas = $<HTMLCanvasElement>("sim-canvas"), readout = $("sim-readout"), hint = $("sim-hint");
  const worker = new Worker(new URL("./sim.worker.ts", import.meta.url), { type: "module" });
  let last: SimResult | null = null;

  const defaults: Compound[] = ["M", "H", "M", "S"];
  const rebuild = (): void => {
    const n = Number(stops.value) + 1, laps = Number(lapsSel.value);
    stintsBox.replaceChildren();
    for (let i = 0; i < n; i++) {
      const fs = document.createElement("fieldset"); fs.className = "stint";
      const last = i === n - 1;
      fs.innerHTML = `<legend>Stint ${i + 1}</legend>
        <select aria-label="Stint ${i + 1} compound" data-c>${(Object.keys(NAMES) as Compound[]).map((c) => `<option value="${c}"${c === defaults[i] ? " selected" : ""}>${NAMES[c]}</option>`).join("")}</select>
        <input type="number" inputmode="numeric" min="1" max="${laps}" aria-label="Stint ${i + 1} laps" data-l value="${last ? "" : Math.round(laps / n)}" ${last ? 'readonly placeholder="rest"' : ""} />`;
      stintsBox.append(fs);
    }
    refreshLast();
  };
  const refreshLast = (): void => {
    const rows = [...stintsBox.querySelectorAll<HTMLInputElement>("[data-l]")];
    const total = Number(lapsSel.value);
    const used = rows.slice(0, -1).reduce((a, r) => a + (Number(r.value) || 0), 0);
    rows[rows.length - 1].value = String(Math.max(0, total - used));
  };
  const readStints = (): { ok: true; stints: SimInput["stints"] } | { ok: false; msg: string } => {
    refreshLast();
    const comps = [...stintsBox.querySelectorAll<HTMLSelectElement>("[data-c]")].map((s) => s.value as Compound);
    const laps = [...stintsBox.querySelectorAll<HTMLInputElement>("[data-l]")].map((i) => Math.floor(Number(i.value)));
    if (laps.some((l) => !(l >= 1))) return { ok: false, msg: "Each stint needs at least 1 lap. Shorten the earlier stints." };
    return { ok: true, stints: comps.map((compound, i) => ({ compound, laps: laps[i] })) };
  };

  stops.addEventListener("change", rebuild);
  lapsSel.addEventListener("change", rebuild);
  stintsBox.addEventListener("input", refreshLast);

  worker.onmessage = (e: MessageEvent<SimResult>) => {
    last = e.data; draw(last);
    const m = last.finishMedian;
    readout.textContent = `MEDIAN +${m.toFixed(1)} s · P10–P90 ${last.finishSpread.toFixed(1)} s · SC in ${(last.scShare * 100).toFixed(0)}% of runs`;
    ($("sim-run") as HTMLButtonElement).disabled = false;
  };
  worker.onerror = () => { hint.textContent = "The simulator worker failed to start in this browser."; };

  const run = (): void => {
    const s = readStints();
    if (!s.ok) { hint.textContent = s.msg; return; }
    hint.textContent = "Pit stop costs 22 s; a safety car happens in about 35% of runs.";
    ($("sim-run") as HTMLButtonElement).disabled = true;
    const input: SimInput = { laps: Number(lapsSel.value), runs: Number($<HTMLSelectElement>("sim-runs").value), seed: Math.floor(Math.random() * 2 ** 31), pitLoss: 22, stints: s.stints };
    worker.postMessage(input);
  };
  form.addEventListener("submit", (e) => { e.preventDefault(); run(); });
  document.getElementById("sim-jump")?.addEventListener("click", () => window.setTimeout(run, 600));

  new ResizeObserver(() => { if (last) draw(last); }).observe(canvas);
  rebuild();
  // first run when the section scrolls into view
  new IntersectionObserver((en, obs) => { if (en[0].isIntersecting) { run(); obs.disconnect(); } }, { rootMargin: "200px" }).observe(canvas);

  function draw(r: SimResult): void {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const W = canvas.clientWidth, H = canvas.clientHeight;
    canvas.width = W * dpr; canvas.height = H * dpr;
    const ctx = canvas.getContext("2d")!; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const padL = 46, padB = 26, padT = 10, padR = 10;
    let lo = Infinity, hi = -Infinity;
    for (let i = 0; i < r.drawn * r.laps; i++) { const v = r.traces[i]; if (v < lo) lo = v; if (v > hi) hi = v; }
    lo = Math.min(0, lo); const span = hi - lo || 1;
    const X = (lap: number): number => padL + (lap / (r.laps - 1)) * (W - padL - padR);
    const Y = (v: number): number => padT + (1 - (v - lo) / span) * (H - padT - padB);
    // grid + axes
    ctx.strokeStyle = "#1C2027"; ctx.fillStyle = "#8d929b"; ctx.font = "10px JetBrains Mono, monospace"; ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const v = lo + (span * i) / 4, y = Y(v);
      ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
      ctx.fillText(`${v.toFixed(0)}s`, 6, y + 3);
    }
    for (let l = 0; l < r.laps; l += Math.ceil(r.laps / 6)) ctx.fillText(`L${l + 1}`, X(l) - 8, H - 8);
    // fan
    ctx.strokeStyle = "rgba(245,165,36,0.07)"; ctx.lineWidth = 1;
    for (let k = 0; k < r.drawn; k++) {
      ctx.beginPath();
      for (let l = 0; l < r.laps; l++) { const x = X(l), y = Y(r.traces[k * r.laps + l]); l ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }
      ctx.stroke();
    }
    // p10/p90 dashed + median
    ctx.setLineDash([4, 4]); ctx.strokeStyle = "rgba(232,230,225,0.45)";
    for (const arr of [r.p10, r.p90]) { ctx.beginPath(); arr.forEach((v, l) => (l ? ctx.lineTo(X(l), Y(v)) : ctx.moveTo(X(l), Y(v)))); ctx.stroke(); }
    ctx.setLineDash([]);
    ctx.strokeStyle = "#FF5A1F"; ctx.lineWidth = 2.4; ctx.shadowColor = "#FF5A1F"; ctx.shadowBlur = 8;
    ctx.beginPath(); r.median.forEach((v, l) => (l ? ctx.lineTo(X(l), Y(v)) : ctx.moveTo(X(l), Y(v)))); ctx.stroke();
    ctx.shadowBlur = 0;
  }
}
