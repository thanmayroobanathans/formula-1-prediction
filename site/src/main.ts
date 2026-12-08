import "./styles.css";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { EngineAudio, loadMuted, revLevel } from "./audio";
import { loadLatest } from "./data";
import { renderDossier } from "./dossier";
import { renderFurnace, startEmbers } from "./furnace";
import { initSimulator } from "./simui";
import type { Garage } from "./scene";

document.documentElement.classList.add("js");
gsap.registerPlugin(ScrollTrigger);
const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Card copy is the approved design copy, kept word for word for visitors.
const CARDS: [string, string][] = [
  ["3D Garage", "A fluid, orbitable 3D car on wet tarmac: rain, fog, reflections, scroll-driven camera moves. Three.js with compressed models so it stays smooth on phones."],
  ["Engine Audio", "Press Ignite: a synthesised V6 turbo-hybrid revs through the gears, with turbo whistle and downshift crackle. Sound is off until you ask for it."],
  ["The Furnace", "The prediction core: neural network plus quant models. Probabilities heat from steel-blue to molten orange, with embers rising as confidence climbs."],
  ["Race Dossier", "Every Grand Prix gets a case file: track, weather window, tyre strategy, safety-car risk, and a LaTeX PDF preview generated on GitHub."],
  ["Strategy Simulator", "Monte Carlo race strategy in the browser: pick stops and compounds, watch thousands of race traces fan out like searchlights."],
  ["Beat the Bookie", "Model odds sit beside bookmaker odds, and the edge glows amber. Post-race, the engine grades itself in public."],
  ["Driver Files", "Each driver is a dossier: form, pace trends, tyre management and the real-world factors the engine is tracking."],
  ["Zero-cost Stack", "Static site on GitHub Pages, predictions as JSON from GitHub Actions. No paid APIs, no servers, nothing to bill you."],
];
$("cards").innerHTML = CARDS.map(([t, d], i) => `<article class="card reveal"><span class="n">${String(i + 1).padStart(2, "0")}</span><h3>${t}</h3><p>${d}</p></article>`).join("");

/* ---------- audio + ignite ---------- */
const audio = new EngineAudio();
let garage: Garage | null = null;
const muteBtn = $<HTMLButtonElement>("mute");
const paintMute = (): void => {
  muteBtn.setAttribute("aria-pressed", String(audio.muted));
  muteBtn.setAttribute("aria-label", audio.muted ? "Unmute engine sound" : "Mute engine sound");
  muteBtn.firstElementChild!.textContent = audio.muted ? "🔇" : "🔊";
};
audio.muted = loadMuted();
paintMute();
muteBtn.addEventListener("click", () => { audio.setMuted(!audio.muted); paintMute(); });

let revRaf = 0;
function revLoop(): void {
  const t = audio.elapsed();
  garage?.render();
  if (t >= 0) revRaf = requestAnimationFrame(revLoop); else revRaf = 0;
}
async function ignite(): Promise<void> {
  await audio.ignite();
  if (!revRaf) revRaf = requestAnimationFrame(revLoop);
}
$("ignite").addEventListener("click", () => void ignite());
$("ignite-top").addEventListener("click", () => void ignite());

/* ---------- 3D garage, lazy ---------- */
function webglOk(): boolean {
  try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch { return false; }
}
async function bootGarage(): Promise<void> {
  const stage = $("stage"), note = $("stage-note");
  if (!webglOk()) { note.textContent = "3D scene unavailable on this device · showing the static layout"; return; }
  try {
    const { createGarage } = await import("./scene");
    garage = await createGarage(stage, {
      reduced,
      onLowPower: () => { note.textContent = "Low power mode · rain, reflections and beams off to keep things smooth"; },
    });
    garage.setRevSource(() => { const t = audio.elapsed(); return t >= 0 ? revLevel(t) : 0; });
    if (reduced) note.textContent = "Reduced motion · static render, drag to look around";
    else note.textContent = "1984 turbo-era silhouette · swaps for the licensed 3D TG184 model in the live build";
    ScrollTrigger.create({
      trigger: ".hero", start: "top top", end: "bottom top", scrub: true,
      onUpdate: (self) => garage?.setScroll(self.progress),
    });
  } catch (e) {
    console.warn("3D scene failed to start", e);
    note.textContent = "3D scene unavailable on this device · showing the static layout";
  }
}
const idle = (window as unknown as { requestIdleCallback?: (cb: () => void) => void }).requestIdleCallback;
const afterPaint = (cb: () => void): void => (idle ? idle(cb) : void window.setTimeout(cb, 150));
window.addEventListener("load", () => afterPaint(() => void bootGarage()), { once: true });

/* ---------- data ---------- */
(async () => {
  const res = await loadLatest();
  renderFurnace(res.ok ? res.data : null, res.ok ? undefined : res.reason);
  await renderDossier(res.ok ? res.data : null);
  startEmbers(reduced);
  initSimulator();
  if (!reduced) {
    gsap.utils.toArray<HTMLElement>(".reveal, .furnace-copy, #furnace-panel, .case, .dossier h2, .sim h2, .spec h2").forEach((el) => {
      gsap.fromTo(el, { opacity: 0, y: 22 }, { opacity: 1, y: 0, duration: 0.7, ease: "power2.out", scrollTrigger: { trigger: el, start: "top 88%", once: true } });
    });
  }
})();
