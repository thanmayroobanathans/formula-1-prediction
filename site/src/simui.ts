import type { Compound } from "./sim";
import type { SimInput, SimResult } from "./sim";
import { SimPlot } from "./simplot";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const NAMES: Record<Compound, string> = { S: "Soft", M: "Medium", H: "Hard", W: "Full wet" };

export function initSimulator(): void {
  const form = $<HTMLFormElement>("sim-form");
  const stops = $<HTMLSelectElement>("sim-stops"), lapsSel = $<HTMLSelectElement>("sim-laps");
  const stintsBox = $("stints"), canvas = $<HTMLCanvasElement>("sim-canvas"), readout = $("sim-readout"), hint = $("sim-hint");
  const worker = new Worker(new URL("./sim.worker.ts", import.meta.url), { type: "module" });
  const plot = new SimPlot(canvas);
  let lastInput: SimInput | null = null;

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
  const bar = document.getElementById("stint-bar");
  const refreshLast = (): void => {
    const rows = [...stintsBox.querySelectorAll<HTMLInputElement>("[data-l]")];
    const total = Number(lapsSel.value);
    const used = rows.slice(0, -1).reduce((a, r) => a + (Number(r.value) || 0), 0);
    rows[rows.length - 1].value = String(Math.max(0, total - used));
    paintBar(rows, total);
  };
  // the strategy as a strip of tyre colours, one segment per stint (decorative: the form says it in words)
  const paintBar = (rows: HTMLInputElement[], total: number): void => {
    if (!bar) return;
    const comps = [...stintsBox.querySelectorAll<HTMLSelectElement>("[data-c]")].map((s) => s.value);
    bar.replaceChildren(...rows.map((r, i) => {
      const seg = document.createElement("span");
      seg.className = `seg c-${comps[i] ?? "M"}`;
      seg.style.flexGrow = String(Math.max(Number(r.value) || 0, 0) / Math.max(total, 1));
      seg.textContent = comps[i] ?? "";
      return seg;
    }));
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
  stintsBox.addEventListener("change", refreshLast);

  worker.onmessage = (e: MessageEvent<SimResult>) => {
    const r = e.data;
    const pitLaps: number[] = [];
    let acc = 0;
    for (const st of (lastInput?.stints ?? []).slice(0, -1)) { acc += st.laps; pitLaps.push(acc); }
    plot.show(r, { pitLaps });
    readout.textContent = `Median time lost: ${r.finishMedian.toFixed(1)} s · middle 80% of races within ${r.finishSpread.toFixed(1)} s · safety car in ${(r.scShare * 100).toFixed(0)}% of runs`;
    ($("sim-run") as HTMLButtonElement).disabled = false;
  };
  worker.onerror = () => { hint.textContent = "The simulator worker failed to start in this browser."; };

  const run = (): void => {
    const s = readStints();
    if (!s.ok) { hint.textContent = s.msg; return; }
    hint.textContent = "A pit stop costs 22 s; a safety car happens in about 35% of runs.";
    ($("sim-run") as HTMLButtonElement).disabled = true;
    const input: SimInput = { laps: Number(lapsSel.value), runs: Number($<HTMLSelectElement>("sim-runs").value), seed: Math.floor(Math.random() * 2 ** 31), pitLoss: 22, stints: s.stints };
    lastInput = input;
    worker.postMessage(input);
  };
  form.addEventListener("submit", (e) => { e.preventDefault(); run(); });

  rebuild();
  // first run when the section scrolls into view
  new IntersectionObserver((en, obs) => { if (en[0].isIntersecting) { run(); obs.disconnect(); } }, { rootMargin: "200px" }).observe(canvas);

}
