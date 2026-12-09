/**
 * Small interaction layer: View Transitions for in-page swaps, magnetic primary buttons,
 * a cursor spotlight on cards and panels, and the light sweep across the garage when the
 * era changes. Everything is skipped for reduced motion; magnetism and the spotlight are
 * also skipped on touch (coarse pointer) devices.
 */
import gsap from "gsap";

const reduced = (): boolean => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const finePointer = (): boolean => window.matchMedia("(pointer: fine)").matches;

/** Run a DOM update inside a View Transition when the browser supports it. */
export function withTransition(update: () => void): void {
  const doc = document as Document & { startViewTransition?: (cb: () => void) => unknown };
  if (reduced() || typeof doc.startViewTransition !== "function") { update(); return; }
  doc.startViewTransition(update);
}

/** Buttons drift towards the pointer (max ~10 px) and spring back on leave. */
export function magnetic(selector: string): void {
  if (reduced() || !finePointer()) return;
  document.querySelectorAll<HTMLElement>(selector).forEach((el) => {
    const x = gsap.quickTo(el, "x", { duration: 0.35, ease: "power3.out" });
    const y = gsap.quickTo(el, "y", { duration: 0.35, ease: "power3.out" });
    el.addEventListener("pointermove", (e) => {
      const r = el.getBoundingClientRect();
      x(((e.clientX - r.left) / r.width - 0.5) * 18);
      y(((e.clientY - r.top) / r.height - 0.5) * 12);
    });
    el.addEventListener("pointerleave", () => { x(0); y(0); });
  });
}

/** A soft amber spotlight that follows the cursor inside cards and panels. */
export function spotlight(selector: string): void {
  if (reduced() || !finePointer()) return;
  document.addEventListener("pointermove", (e) => {
    const el = (e.target as HTMLElement | null)?.closest<HTMLElement>(selector);
    if (!el) return;
    const r = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${e.clientX - r.left}px`);
    el.style.setProperty("--my", `${e.clientY - r.top}px`);
  }, { passive: true });
}

/** Sweep a band of light across the garage (era switch). */
export function lightSweep(stage: HTMLElement): void {
  if (reduced()) return;
  stage.classList.remove("sweep");
  void stage.offsetWidth; // restart the animation
  stage.classList.add("sweep");
}
