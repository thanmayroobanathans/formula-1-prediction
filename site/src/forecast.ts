import { raceStatus } from "./data";
import type { Latest } from "./schema";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const esc = (s: string): string => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
const pct = (p: number): string => `${(p * 100).toFixed(p < 0.1 ? 1 : 0)}%`;

/** Rows shown before "Show all". */
export const TOP_N = 10;
/** Rows in the hero's timing tower. */
export const TOWER_N = 6;

export function renderForecast(latest: Latest | null, reason?: string, now = new Date()): void {
  const rows = $("rows"), more = $<HTMLButtonElement>("rows-more"), empty = $("forecast-empty");
  rows.replaceChildren();
  $("tower").replaceChildren();
  more.hidden = true;
  if (!latest) {
    $("h-race").textContent = "No forecast published yet";
    empty.hidden = false;
    empty.textContent = `The forecast appears here after the engine's next run. ${reason ?? ""}`;
    return;
  }
  const status = raceStatus(latest, now);
  $("race-status").textContent = status.label;
  $("h-race").textContent = latest.raceName;
  $("race-meta").textContent = status.detail;
  $("model-label").textContent = latest.modelLabel ? `Model: ${latest.modelLabel}` : "";

  const drivers = [...latest.drivers].sort((a, b) => b.winProb - a.winProb);
  const top = Math.max(drivers[0]?.winProb ?? 0, 0.0001);
  // timing tower: the top 6, the favourite in timing purple (the colour of a fastest sector)
  $("tower").innerHTML = drivers.slice(0, TOWER_N).map((d, i) => `
    <li class="tower-row${i === 0 ? " best" : ""}">
      <span class="pos">${i + 1}</span>
      <span class="code" title="${esc(d.name)}">${esc(d.code)}</span>
      <span class="sr-only">${esc(d.name)}</span>
      <span class="pct">${pct(d.winProb)}</span>
      <span class="meter"><span class="fill" data-w="${((d.winProb / top) * 100).toFixed(1)}"></span></span>
    </li>`).join("");
  $("tower").querySelectorAll<HTMLElement>(".fill[data-w]").forEach((b) => { b.style.width = `${b.dataset.w}%`; });

  const max = Math.max(...drivers.map((d) => d.winProb), 0.0001);
  rows.innerHTML = drivers.map((d, i) => `
    <tr${i >= TOP_N ? " hidden" : ""}${i === 0 ? ' class="best"' : ""}>
      <td class="muted">${i + 1}</td>
      <th scope="row"><span class="code">${esc(d.code)}</span> <span class="name">${esc(d.name)}</span>${d.team ? `<span class="muted small team"> ${esc(d.team)}</span>` : ""}</th>
      <td class="num win">${pct(d.winProb)}</td>
      <td class="num">${d.podiumProb !== undefined ? pct(d.podiumProb) : "–"}</td>
      <td class="bar-col"><span class="bar" data-w="${((d.winProb / max) * 100).toFixed(1)}"></span></td>
    </tr>`).join("");
  // Widths via the CSSOM, not style="" in the HTML, so the CSP can keep style-src 'self'.
  rows.querySelectorAll<HTMLElement>(".bar[data-w]").forEach((b) => { b.style.width = `${b.dataset.w}%`; });

  if (drivers.length > TOP_N) {
    more.hidden = false;
    const label = (open: boolean): void => {
      more.setAttribute("aria-expanded", String(open));
      more.textContent = open ? `Show top ${TOP_N}` : `Show all ${drivers.length} drivers`;
    };
    label(false);
    more.onclick = () => {
      const open = more.getAttribute("aria-expanded") !== "true";
      [...rows.children].forEach((tr, i) => { if (i >= TOP_N) (tr as HTMLElement).hidden = !open; });
      label(open);
    };
  }
}
