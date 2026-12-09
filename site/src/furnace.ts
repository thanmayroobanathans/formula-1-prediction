import { heat } from "./data";
import type { Latest } from "./schema";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;

/** Text-safe variant of the heat colour (steel-blue lightened for 4.5:1 contrast on the panel). */
const textHeat = (p: number): string => (p < 0.1 ? "#86A4C2" : heat(p));

/** Rows shown before "Show all": the top ten. */
export const TOP_N = 10;

export function renderFurnace(latest: Latest | null, reason?: string): void {
  const more = $("bars-more") as HTMLButtonElement;
  more.hidden = true;
  const bars = $("bars"), empty = $("furnace-empty"), title = $("furnace-title"), tag = $("furnace-tag"), stats = $("furnace-stats");
  bars.replaceChildren();
  if (!latest) {
    empty.hidden = false;
    empty.textContent = `No forecast published yet. ${reason ?? ""} The engine's workflow writes data/predictions/latest.json after each run.`;
    title.textContent = "WIN PROBABILITY · NO DATA";
    tag.textContent = "";
    stats.replaceChildren();
    setIntensity(0);
    return;
  }
  empty.hidden = true;
  title.textContent = `WIN PROBABILITY · ${latest.raceName.toUpperCase()}`;
  tag.textContent = new Date(latest.generatedAt).toISOString().slice(0, 10);
  const drivers = [...latest.drivers].sort((a, b) => b.winProb - a.winProb);
  const max = Math.max(...drivers.map((d) => d.winProb), 0.0001);
  const hasEdge = drivers.some((d) => d.edge !== undefined);
  const hasOdds = hasEdge || drivers.some((d) => d.bookmakerOdds !== undefined);

  drivers.forEach((d, i) => {
    const li = document.createElement("li");
    li.className = "bar"; li.tabIndex = 0;
    if (i >= TOP_N) li.hidden = true;
    const colour = heat(d.winProb);
    const pct = `${(d.winProb * 100).toFixed(1)}%`;
    li.setAttribute("aria-label", `${d.name}, ${pct} chance to win${d.edge !== undefined ? `, edge ${(d.edge * 100).toFixed(1)} points over the bookmaker` : ""}`);
    li.innerHTML = `<span class="who">${d.code}<small>${escapeHtml(d.name)}${d.team ? " · " + escapeHtml(d.team) : ""}</small></span>
      <span class="pct" style="color:${textHeat(d.winProb)}">${pct}</span>
      <span class="track"><span class="fill${d.winProb >= 0.25 ? " glow" : ""}" style="--c:${colour};background:${colour}" data-w="${(d.winProb / max) * 100}"></span></span>`;
    if (d.bookmakerOdds !== undefined || d.modelOdds !== undefined || d.edge !== undefined) {
      const o = document.createElement("span"); o.className = "odds";
      const parts: string[] = [];
      if (d.modelOdds !== undefined) parts.push(`Model ${d.modelOdds.toFixed(2)}`);
      if (d.bookmakerOdds !== undefined) parts.push(`Book ${d.bookmakerOdds.toFixed(2)}`);
      o.textContent = parts.join(" · ");
      if (d.edge !== undefined) {
        const e = document.createElement("b");
        e.className = d.edge >= 0 ? "edge-pos" : "edge-neg";
        e.textContent = ` · edge ${d.edge >= 0 ? "+" : ""}${(d.edge * 100).toFixed(1)} pts`;
        o.append(e);
      }
      li.append(o);
    }
    bars.append(li);
    window.setTimeout(() => {
      const f = li.querySelector<HTMLElement>(".fill");
      if (f) f.style.width = `${f.dataset.w}%`;
    }, 120 + i * 45);
  });

  if (drivers.length > TOP_N) {
    more.hidden = false;
    const label = (open: boolean): void => {
      more.setAttribute("aria-expanded", String(open));
      more.textContent = open ? `Show top ${TOP_N}` : `Show all ${drivers.length}`;
    };
    label(false);
    more.onclick = () => {
      const open = more.getAttribute("aria-expanded") !== "true";
      [...bars.children].forEach((li, i) => {
        if (i < TOP_N) return;
        (li as HTMLElement).hidden = !open;
        const f = li.querySelector<HTMLElement>(".fill");
        if (open && f) f.style.width = `${f.dataset.w}%`;
      });
      label(open);
      if (open) (bars.children[TOP_N] as HTMLElement | undefined)?.focus();
    };
  }

  const top = drivers[0];
  const bestEdge = hasEdge ? drivers.reduce((a, b) => ((b.edge ?? -9) > (a.edge ?? -9) ? b : a)) : null;
  // labels are the design copy: "sims / Monte Carlo runs", "model / Neural net + quant", "edge / vs bookmaker odds"
  stats.innerHTML = `
    <div class="stat"><dd>${latest.sims ? `${latest.sims.toLocaleString("en")} sims` : "[N] sims"}</dd><dt>Monte Carlo runs</dt></div>
    <div class="stat"><dd>${escapeHtml(modelCode(latest.modelLabel))}</dd><dt>Neural net + quant</dt></div>
    ${hasOdds ? `<div class="stat"><dd>${bestEdge && bestEdge.edge !== undefined ? `${bestEdge.code} ${bestEdge.edge >= 0 ? "+" : ""}${(bestEdge.edge * 100).toFixed(1)}` : "ODDS"}</dd><dt>vs bookmaker odds</dt></div>` : ""}`;
  setIntensity(top.winProb);
}

/** "Car and driver strength, sharper at the front (M1)" -> "M1"; falls back to MODEL. */
const modelCode = (label?: string): string => label?.match(/\(([A-Z]\d+)\)/)?.[1] ?? "MODEL";

const escapeHtml = (s: string): string => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

/* ---------- embers ---------- */
let intensity = 0.2;
export function setIntensity(topProb: number): void { intensity = Math.max(0.1, Math.min(1, topProb * 1.8)); }

export function startEmbers(reduced: boolean): void {
  const canvas = $("embers") as unknown as HTMLCanvasElement;
  const ctx = canvas.getContext("2d");
  if (!ctx || reduced) return;
  type P = { x: number; y: number; vx: number; vy: number; r: number; life: number; max: number };
  const ps: P[] = [];
  let w = 0, h = 0, dpr = 1, visible = false, raf = 0;
  const fit = (): void => {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  fit();
  new ResizeObserver(fit).observe(canvas);
  const spawn = (): void => {
    const max = 160 + Math.random() * 220;
    ps.push({ x: Math.random() * w, y: h + 6, vx: (Math.random() - 0.5) * 0.35, vy: -(0.35 + Math.random() * 0.9), r: 0.6 + Math.random() * 1.8, life: 0, max });
  };
  const frame = (): void => {
    if (!visible) return;
    raf = requestAnimationFrame(frame);
    ctx.clearRect(0, 0, w, h);
    const rate = (w / 900) * intensity * 0.9;
    for (let i = 0; i < rate; i++) if (Math.random() < Math.min(1, rate - i)) spawn();
    ctx.globalCompositeOperation = "lighter";
    for (let i = ps.length - 1; i >= 0; i--) {
      const p = ps[i];
      p.life++; p.x += p.vx + Math.sin(p.life * 0.05 + i) * 0.15; p.y += p.vy;
      const k = p.life / p.max;
      if (k >= 1 || p.y < -10) { ps.splice(i, 1); continue; }
      const a = (1 - k) * 0.8;
      ctx.fillStyle = `rgba(255,${Math.floor(90 + 80 * (1 - k))},31,${a})`;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
    }
  };
  new IntersectionObserver(([e]) => {
    visible = e.isIntersecting;
    cancelAnimationFrame(raf);
    if (visible) frame();
  }).observe(canvas);
}
