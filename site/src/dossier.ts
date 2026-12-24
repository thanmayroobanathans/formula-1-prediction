import { loadDossier } from "./data";
import { isWebUrl, type Latest } from "./schema";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const esc = (s: string): string => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

export async function renderBrief(latest: Latest | null): Promise<void> {
  const facts = $("facts"), note = $("brief-note"), pdf = $<HTMLAnchorElement>("pdf-btn");
  const res = latest ? await loadDossier(latest.raceId) : null;
  if (!res?.ok) {
    facts.replaceChildren();
    note.textContent = "No race brief published yet.";
    return;
  }
  const d = res.data;
  const cells: [string, string][] = [["Circuit", d.car], ["Weather", d.weather], ["Expected finish", d.gridToFinish], ["Retirement risk", d.safetyCar]];
  if (d.strategy) cells.push(["Podium picks", d.strategy.replace(/^Podium picks:\s*/, "")]);
  facts.innerHTML = cells.map(([k, v]) => `<div class="fact"><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join("");
  note.textContent = d.notes ?? "";
  const found = d.pdfUrl ?? latest?.pdfUrl;
  const url = found && isWebUrl(found) ? found : undefined; // the schema already drops others; belt and braces
  pdf.hidden = !url;
  if (url) pdf.href = url;
}
