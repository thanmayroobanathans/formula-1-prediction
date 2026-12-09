import { withTransition } from "./motion";
import { loadDossier } from "./data";
import type { Dossier, Latest } from "./schema";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const esc = (s: string): string => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

export async function renderDossier(latest: Latest | null): Promise<void> {
  const live = latest ? await loadDossier(latest.raceId) : null;
  const demo = await loadDossier("monaco-1984");
  const tabs = $("dossier-tabs");
  tabs.replaceChildren();
  const show = (d: Dossier | null, note: string): void => paint(d, latest, note);
  if (live?.ok && demo.ok) {
    const mk = (label: string, d: Dossier, note: string, on: boolean): HTMLButtonElement => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "btn small tab"; b.textContent = label; b.setAttribute("aria-pressed", String(on));
      b.addEventListener("click", () => { tabs.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b))); withTransition(() => show(d, note)); });
      return b;
    };
    tabs.append(mk("Latest race", live.data, "", true), mk("Monaco 1984 demo", demo.data, "Demo dossier from the historical record. Live dossiers use the same format.", false));
    show(live.data, "");
  } else if (live?.ok) show(live.data, "");
  else if (demo.ok) show(demo.data, latest ? `No dossier published yet for ${latest.raceName}; showing the Monaco 1984 demo.` : "Showing the Monaco 1984 demo dossier.");
  else show(null, "");
}

function paint(d: Dossier | null, latest: Latest | null, note: string): void {
  const grid = $("case");
  if (!d) { grid.innerHTML = `<div><h3>Case file</h3><p>No dossier is available yet.</p></div>`; return; }
  $("h-dossier").textContent = `Race Dossier: ${d.title}`;
  const cells: [string, string][] = [[d.demo ? "Car" : "Car / track", d.car], ["Weather", d.weather], ["Grid → finish", d.gridToFinish], [d.demo ? "Red flag" : "Safety car / risk", d.safetyCar]];
  grid.innerHTML = cells.map(([k, v]) => `<div><h3>${esc(k)}</h3><p>${esc(v)}</p></div>`).join("");
  $("dossier-note").textContent = [d.strategy ? `Strategy: ${d.strategy}` : "", d.notes ?? "", note].filter(Boolean).join(" ");
  const pdf = $("pdf-btn") as HTMLAnchorElement;
  const url = d.pdfUrl ?? latest?.pdfUrl;
  if (url) { pdf.href = url; pdf.removeAttribute("aria-disabled"); pdf.title = ""; pdf.style.opacity = ""; pdf.style.cursor = ""; }
  else {
    pdf.removeAttribute("href"); pdf.setAttribute("aria-disabled", "true");
    pdf.title = "The LaTeX PDF preview is published by the engine's race-report workflow when available.";
    pdf.style.opacity = "0.55"; pdf.style.cursor = "not-allowed";
  }
}
