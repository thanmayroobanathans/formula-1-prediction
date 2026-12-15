import { raceStatus } from "./data";
import type { Latest } from "./schema";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const esc = (s: string): string => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
const pct = (p: number): string => `${(p * 100).toFixed(p < 0.1 ? 1 : 0)}%`;

/** Rows shown before "Show all". */
export const TOP_N = 10;

export function renderForecast(latest: Latest | null, reason?: string, now = new Date()): void {
  const rows = $("rows"), more = $<HTMLButtonElement>("rows-more"), empty = $("forecast-empty");
  rows.replaceChildren();
  $("podium").replaceChildren();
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
  $("podium").innerHTML = drivers.slice(0, 3).map((d, i) => `
    <li class="card pod">
      <span class="rank">${i + 1}</span>
      <span class="who"><b>${esc(d.name)}</b><span class="muted small">${esc(d.team ?? d.code)}</span></span>
      <span class="big">${pct(d.winProb)}<span class="muted small"> to win</span></span>
      ${d.podiumProb !== undefined ? `<span class="muted small">${pct(d.podiumProb)} podium</span>` : ""}
    </li>`).join("");

  const max = Math.max(...drivers.map((d) => d.winProb), 0.0001);
  rows.innerHTML = drivers.map((d, i) => `
    <tr${i >= TOP_N ? " hidden" : ""}>
      <td class="muted">${i + 1}</td>
      <th scope="row"><span class="code">${esc(d.code)}</span> ${esc(d.name)}${d.team ? `<span class="muted small team"> ${esc(d.team)}</span>` : ""}</th>
      <td class="num">${pct(d.winProb)}</td>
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
