/* Loads the 3D hero only when it can run: WebGL available, then after first paint (the
   three.js chunk is split off). Pauses when the hero is off screen or the tab is hidden.
   Reduced motion: one still frame (drag still turns the car), no rain, no orbit. */
export function initHero(): void {
  const canvas = document.getElementById("stage") as HTMLCanvasElement | null;
  const hero = document.getElementById("top");
  if (!canvas || !hero) return;
  const probe = document.createElement("canvas");
  if (!(probe.getContext("webgl2") || probe.getContext("webgl"))) {
    hero.classList.add("no-webgl");
    return;
  }
  const motion = !matchMedia("(prefers-reduced-motion: reduce)").matches;
  const boot = async () => {
    const { createStage } = await import("./scene/stage");
    let stage;
    try {
      stage = createStage(canvas, { motion });
    } catch {
      hero.classList.add("no-webgl");
      return;
    }
    hero.classList.add("scene-ready");
    let visible = true;
    const update = () => (visible && !document.hidden ? stage.start() : stage.stop());
    new IntersectionObserver((e) => { visible = e[0].isIntersecting; update(); }).observe(hero);
    document.addEventListener("visibilitychange", update);
    update();
  };
  const idle = (window as Window & { requestIdleCallback?: (cb: () => void) => void }).requestIdleCallback;
  if (idle) idle(() => void boot()); else setTimeout(() => void boot(), 120);
}
