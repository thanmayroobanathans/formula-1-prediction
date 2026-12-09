import "./styles.css";
import gsap from "gsap";
import Lenis from "lenis";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { EngineAudio, loadMuted, revLevel } from "./audio";
import { loadLatest } from "./data";
import { renderDossier } from "./dossier";
import { renderFurnace, startEmbers } from "./furnace";
import { initSimulator } from "./simui";
import { lightSweep, magnetic, spotlight, withTransition } from "./motion";
import type { Garage } from "./scene";
import { CARS, type CarId } from "./cars";

document.documentElement.classList.add("js");
gsap.registerPlugin(ScrollTrigger);

/* ---------- fluid scrolling (off for reduced motion) ---------- */
if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const lenis = new Lenis({ lerp: 0.085, wheelMultiplier: 0.9, anchors: { offset: -64 } });
  lenis.on("scroll", ScrollTrigger.update);
  // px/s for the garage's fast-scroll chromatic aberration (Lenis velocity is px per frame)
  lenis.on("scroll", (l: Lenis) => garage?.setScrollVelocity(l.velocity * 60));
  gsap.ticker.add((t) => lenis.raf(t * 1000));
  gsap.ticker.lagSmoothing(0);
  document.documentElement.classList.add("lenis");
}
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
// Card 02 follows the car in the garage; the 2026 line is the design copy word for word.
const ENGINE_COPY: Record<CarId, string> = {
  "1984": "Press Ignite: a synthesised 1.5 L turbo four revs through the gears, with wastegate chatter, turbo whistle and downshift crackle. Sound is off until you ask for it.",
  "1998": "Press Ignite: a synthesised 3.0 L V10 screams through the gears towards 17,000 rpm, with downshift crackle. Sound is off until you ask for it.",
  "2026": CARDS[1][1],
};
$("cards").innerHTML = CARDS.map(([t, d], i) => `<article class="card reveal"><span class="n">${String(i + 1).padStart(2, "0")}</span><h3>${t}</h3><p${i === 1 ? ' id="engine-copy" aria-live="polite"' : ""}>${d}</p></article>`).join("");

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

/* ---------- showroom: three original cars ---------- */
let carId: CarId = "1984";
function paintShowroom(): void {
  const tabs = $("car-tabs");
  const hadFocus = tabs.contains(document.activeElement);
  tabs.innerHTML = CARS.map((c) => `<button type="button" class="car-tab" data-car="${c.id}" aria-pressed="${c.id === carId}"><span>${c.id}</span>${c.name.replace(/^\d+ /, "")}</button>`).join("");
  const c = CARS.find((x) => x.id === carId)!;
  if (hadFocus) tabs.querySelector<HTMLButtonElement>(`[data-car="${carId}"]`)?.focus();
  $("car-spec").textContent = `${c.engine} · ${c.signature}`;
  $("engine-copy").textContent = ENGINE_COPY[carId];
  audio.setVoice({ era: carId, cylinders: c.cylinders, redline: c.redline, turbo: c.id !== "1998" });
}
paintShowroom();
$("car-tabs").addEventListener("click", (e) => {
  const b = (e.target as HTMLElement).closest<HTMLButtonElement>("[data-car]");
  if (!b) return;
  carId = b.dataset.car as CarId;
  garage?.setCar(carId);
  lightSweep($("stage"));
  withTransition(paintShowroom);
});

/* ---------- 3D garage, lazy ---------- */
/** WebGPURenderer needs WebGPU or, as its fallback, WebGL2. */
function gpuOk(): boolean {
  if ("gpu" in navigator) return true;
  try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; }
}
async function bootGarage(): Promise<void> {
  const stage = $("stage"), note = $("stage-note");
  if (!gpuOk()) { note.textContent = "3D scene unavailable on this device · showing the static layout"; return; }
  try {
    const { createGarage } = await import("./scene");
    garage = await createGarage(stage, {
      reduced,
      onLowPower: () => { note.textContent = "Low power mode · rain, reflections and beams off to keep things smooth"; },
      onPan: (p) => audio.setPan(p),
    });
    // paint reflections follow the pointer over the hero
    if (!reduced) {
      $("garage").addEventListener("pointermove", (e) => {
        garage?.setPointer((e.clientX / innerWidth) * 2 - 1, (e.clientY / innerHeight) * 2 - 1);
      }, { passive: true });
    }
    garage.setRevSource(() => { const t = audio.elapsed(); return t >= 0 ? revLevel(t) : 0; });
    if (reduced) note.textContent = "Reduced motion · static render, drag to look around";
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
// The 3D scene (a large chunk plus shader compilation) starts on the first interaction, or
// 2.5 s after load when the visitor just watches, so it never competes with first paint.
let booted = false;
const bootOnce = (): void => { if (booted) return; booted = true; afterPaint(() => void bootGarage()); };
window.addEventListener("load", () => window.setTimeout(bootOnce, 2500), { once: true });
for (const ev of ["pointermove", "pointerdown", "keydown", "wheel", "touchstart", "scroll"]) {
  window.addEventListener(ev, bootOnce, { once: true, passive: true });
}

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

/* ---------- interaction polish ---------- */
magnetic(".btn.primary, #ignite, #ignite-top");
spotlight(".card, .panel");
