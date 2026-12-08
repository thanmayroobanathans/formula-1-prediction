/**
 * Cinematic strategy plot (canvas 2D), following the cinema-skill house rules where a browser can:
 * a lit backdrop with out-of-focus lights instead of flat black, a slow eased push-in and drift,
 * the fan drawing on left to right led by a bright dot, slowing through the pit stop, at most two
 * leader-line callouts that pop in with a slight overshoot, a thin bright median with layered haze
 * (not a flat glow), a gentle vignette, and a moment of stillness at the end.
 */
import type { SimResult } from "./sim";

export interface PlotMeta { pitLaps: number[]; pitLoss: number }
interface Bokeh { x: number; y: number; r: number; a: number; warm: boolean }

const DURATION = 4.6; // s, matches a 4-6 s cinematic shot
const easeInOut = (t: number): number => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
const backOut = (t: number): number => { const c = 1.6; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2; };
const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

export class SimPlot {
  private ctx: CanvasRenderingContext2D;
  private res: SimResult | null = null;
  private meta: PlotMeta = { pitLaps: [], pitLoss: 22 };
  private start = 0;
  private raf = 0;
  private bokeh: Bokeh[] = [];
  private lapAt: (u: number) => number = (u) => u;
  private W = 0; private H = 0;

  constructor(private canvas: HTMLCanvasElement, private reduced: boolean) {
    this.ctx = canvas.getContext("2d")!;
    for (let i = 0; i < 26; i++) {
      this.bokeh.push({ x: Math.random(), y: 0.08 + Math.random() * 0.55, r: 6 + Math.random() * 22, a: 0.04 + Math.random() * 0.08, warm: Math.random() < 0.6 });
    }
    new ResizeObserver(() => { this.fit(); if (this.res) this.paint(this.progress()); }).observe(canvas);
    this.fit();
    this.paintBackdropOnly();
  }

  show(res: SimResult, meta: PlotMeta): void {
    this.res = res; this.meta = meta;
    // time warp: the pen slows to a third of its speed around each pit stop so the drop can be felt
    const w = new Float32Array(res.laps);
    for (let l = 0; l < res.laps; l++) w[l] = meta.pitLaps.some((p) => Math.abs(l - p) <= 2) ? 3 : 1;
    const cum = new Float32Array(res.laps + 1);
    for (let l = 0; l < res.laps; l++) cum[l + 1] = cum[l] + w[l];
    this.lapAt = (u) => {
      const target = u * cum[res.laps];
      let l = 0; while (l < res.laps && cum[l + 1] < target) l++;
      const span = cum[l + 1] - cum[l] || 1;
      return Math.min(res.laps - 1, l + (target - cum[l]) / span);
    };
    cancelAnimationFrame(this.raf);
    this.start = performance.now();
    if (this.reduced) { this.paint(1); return; }
    const tick = (): void => {
      const p = this.progress();
      this.paint(p);
      if (p < 1) this.raf = requestAnimationFrame(tick);
    };
    tick();
  }

  private progress(): number { return this.reduced ? 1 : clamp01((performance.now() - this.start) / 1000 / DURATION); }

  private fit(): void {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.W = this.canvas.clientWidth; this.H = this.canvas.clientHeight;
    this.canvas.width = this.W * dpr; this.canvas.height = this.H * dpr;
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  private backdrop(): void {
    const { ctx, W, H } = this;
    // lit backdrop: warm key glow from the upper left, cool fill from the right, haze band near the floor
    ctx.fillStyle = "#07080b"; ctx.fillRect(0, 0, W, H);
    let g = ctx.createRadialGradient(W * 0.22, H * 0.1, 0, W * 0.22, H * 0.1, W * 0.75);
    g.addColorStop(0, "rgba(245,165,36,0.10)"); g.addColorStop(1, "rgba(245,165,36,0)");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    g = ctx.createRadialGradient(W * 0.9, H * 0.35, 0, W * 0.9, H * 0.35, W * 0.5);
    g.addColorStop(0, "rgba(91,122,153,0.10)"); g.addColorStop(1, "rgba(91,122,153,0)");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    for (const b of this.bokeh) {
      const x = b.x * W, y = b.y * H;
      const rg = ctx.createRadialGradient(x, y, 0, x, y, b.r);
      const c = b.warm ? "245,165,36" : "200,214,232";
      rg.addColorStop(0, `rgba(${c},${b.a})`); rg.addColorStop(0.7, `rgba(${c},${b.a * 0.6})`); rg.addColorStop(1, `rgba(${c},0)`);
      ctx.fillStyle = rg; ctx.beginPath(); ctx.arc(x, y, b.r, 0, Math.PI * 2); ctx.fill();
    }
    g = ctx.createLinearGradient(0, H * 0.62, 0, H);
    g.addColorStop(0, "rgba(169,173,181,0)"); g.addColorStop(1, "rgba(169,173,181,0.05)");
    ctx.fillStyle = g; ctx.fillRect(0, H * 0.62, W, H * 0.38);
  }

  private vignette(): void {
    const { ctx, W, H } = this;
    const g = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.max(W, H) * 0.75);
    g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, "rgba(0,0,0,0.55)");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  }

  private paintBackdropOnly(): void { this.backdrop(); this.vignette(); }

  private paint(p: number): void {
    const r = this.res; if (!r) return;
    const { ctx, W, H } = this;
    const narrow = W < 520;
    this.backdrop();

    // slow eased push-in with a small drift to the right; ends still
    const cam = easeInOut(clamp01(p / 0.92));
    const s = 1 + 0.035 * cam, dx = -W * 0.012 * cam;
    ctx.save();
    ctx.translate(W / 2 + dx, H / 2); ctx.scale(s, s); ctx.translate(-W / 2, -H / 2);

    const padL = narrow ? 46 : 62, padR = narrow ? 14 : 24, padT = 24, padB = 34;
    let lo = Infinity, hi = -Infinity;
    for (let i = 0; i < r.drawn * r.laps; i++) { const v = r.traces[i]; if (v < lo) lo = v; if (v > hi) hi = v; }
    lo = Math.min(0, lo); hi = hi + (hi - lo) * 0.18; // headroom for callouts
    const span = hi - lo || 1;
    const X = (lap: number): number => padL + (lap / (r.laps - 1)) * (W - padL - padR);
    const Y = (v: number): number => padT + (1 - (v - lo) / span) * (H - padT - padB);

    // grid fades in first
    const gridA = clamp01(p / 0.12);
    ctx.lineWidth = 1; ctx.font = "10px 'JetBrains Mono', monospace";
    for (let i = 0; i <= 4; i++) {
      const v = lo + (span * i) / 4, y = Y(v);
      ctx.strokeStyle = `rgba(169,173,181,${0.09 * gridA})`;
      ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
      ctx.fillStyle = `rgba(169,173,181,${0.85 * gridA})`; ctx.textAlign = "right"; ctx.fillText(`${v >= 0 ? "+" : ""}${v.toFixed(0)}s`, padL - 8, y + 3); ctx.textAlign = "left";
    }
    const stepL = Math.ceil(r.laps / (narrow ? 4 : 6));
    for (let l = 0; l < r.laps; l += stepL) { ctx.fillStyle = `rgba(169,173,181,${0.85 * gridA})`; ctx.fillText(`L${l + 1}`, X(l) - 8, H - 10); }

    // the pen: progress 0.08..0.86 maps onto laps (warped around pit stops)
    const penU = clamp01((p - 0.08) / 0.78);
    const tip = this.lapAt(easeInOut(penU));
    const lag = 2.2; // fan and band follow a few laps behind the pen
    const fanTip = Math.max(0, tip - lag * (1 - penU));
    const path = (arr: ArrayLike<number>, off: number, upto: number): void => {
      const n = Math.floor(upto);
      ctx.moveTo(X(0), Y(arr[off]));
      for (let l = 1; l <= n; l++) ctx.lineTo(X(l), Y(arr[off + l]));
      if (upto > n && n + 1 < r.laps) {
        const f = upto - n, a = arr[off + n], b = arr[off + n + 1];
        ctx.lineTo(X(n + f), Y(a + (b - a) * f));
      }
    };

    if (penU > 0) {
      // the fan: thousands of futures, very thin, additive so dense paths burn brighter
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = "rgba(245,165,36,0.045)"; ctx.lineWidth = 1;
      const draw = Math.min(r.drawn, narrow ? 220 : 400);
      for (let k = 0; k < draw; k++) { ctx.beginPath(); path(r.traces, k * r.laps, fanTip); ctx.stroke(); }
      ctx.globalCompositeOperation = "source-over";

      // P10-P90 band as a translucent fill that fades downward
      const n = Math.floor(fanTip);
      if (n > 0) {
        ctx.beginPath();
        for (let l = 0; l <= n; l++) (l ? ctx.lineTo : ctx.moveTo).call(ctx, X(l), Y(r.p90[l]));
        for (let l = n; l >= 0; l--) ctx.lineTo(X(l), Y(r.p10[l]));
        ctx.closePath();
        const bg = ctx.createLinearGradient(0, padT, 0, H - padB);
        bg.addColorStop(0, "rgba(255,90,31,0.10)"); bg.addColorStop(1, "rgba(255,90,31,0.02)");
        ctx.fillStyle = bg; ctx.fill();
      }

      // median: layered haze (wide, faint) under a thin bright edge
      const one = new Float32Array(r.median);
      for (const [w, a] of [[10, 0.05], [5, 0.1], [2.6, 0.35]] as const) {
        ctx.strokeStyle = `rgba(255,90,31,${a})`; ctx.lineWidth = w; ctx.lineCap = "round"; ctx.lineJoin = "round";
        ctx.beginPath(); path(one, 0, tip); ctx.stroke();
      }
      ctx.strokeStyle = "#FFB27D"; ctx.lineWidth = 1.2; ctx.beginPath(); path(one, 0, tip); ctx.stroke();

      // leading dot
      const n2 = Math.floor(tip), f2 = tip - n2;
      const vTip = n2 + 1 < r.laps ? r.median[n2] + (r.median[n2 + 1] - r.median[n2]) * f2 : r.median[r.laps - 1];
      const tx = X(tip), ty = Y(vTip);
      const pulse = p >= 0.86 ? 1 + 0.6 * Math.sin(clamp01((p - 0.86) / 0.1) * Math.PI) : 1;
      const halo = ctx.createRadialGradient(tx, ty, 0, tx, ty, 14 * pulse);
      halo.addColorStop(0, "rgba(255,190,140,0.55)"); halo.addColorStop(1, "rgba(255,90,31,0)");
      ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(tx, ty, 14 * pulse, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#FFE3CC"; ctx.beginPath(); ctx.arc(tx, ty, 2.6, 0, Math.PI * 2); ctx.fill();

      // callouts: at most two. First pit stop, and the chequered flag.
      const firstPit = this.meta.pitLaps[0];
      if (firstPit !== undefined && tip >= firstPit) {
        const at = this.lapReachedAt(firstPit);
        this.callout(X(firstPit), Y(r.median[firstPit]), `Pit stop · lap ${firstPit + 1}`,
          this.meta.pitLaps.length > 1 ? `+${this.meta.pitLoss} s in the lane · ${this.meta.pitLaps.length} stops` : `+${this.meta.pitLoss} s in the lane`,
          clamp01((p - at) / 0.06), "up", W);
      }
      if (p >= 0.86) {
        const L = r.laps - 1;
        this.callout(X(L), Y(r.median[L]), `Flag · median +${r.finishMedian.toFixed(1)} s`, `P10–P90 spread ${r.finishSpread.toFixed(1)} s`,
          clamp01((p - 0.86) / 0.06), "upLeft", W);
      }
    }
    ctx.restore();
    this.vignette();
  }

  /** Global progress at which the pen reaches `lap` (inverse of the warped pen). */
  private lapReachedAt(lap: number): number {
    let lo = 0, hi = 1;
    for (let i = 0; i < 18; i++) { const m = (lo + hi) / 2; if (this.lapAt(easeInOut(m)) < lap) lo = m; else hi = m; }
    return 0.08 + hi * 0.78;
  }

  /** Thin white leader line to a label: bold line with a lighter sub-line. Pops in with overshoot. */
  private callout(px: number, py: number, title: string, sub: string, t: number, dir: "up" | "upLeft", W: number): void {
    if (t <= 0) return;
    const { ctx } = this;
    const k = backOut(t);
    ctx.font = "500 12px 'JetBrains Mono', monospace";
    const tw = Math.max(ctx.measureText(title).width, (ctx.font = "11px Inter, sans-serif", ctx.measureText(sub).width));
    let ex = dir === "upLeft" ? px - 46 : px + 30;
    const ey = py - 48;
    let lx = dir === "upLeft" ? ex - tw - 8 : ex + 8;
    // keep the label fully inside the frame
    if (lx + tw > W - 10) { lx = W - 10 - tw; ex = lx - 8; }
    if (lx < 10) { lx = 10; ex = lx + tw + 8; }
    ctx.globalAlpha = clamp01(t * 1.4);
    ctx.strokeStyle = "rgba(232,230,225,0.85)"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(px, py);
    ctx.lineTo(px + (ex - px) * k, py + (ey - py) * k);
    const barEnd = dir === "upLeft" ? Math.min(ex, lx + tw) : Math.max(ex, lx + tw);
    ctx.lineTo(ex + (barEnd - ex) * clamp01(k), ey);
    ctx.stroke();
    ctx.fillStyle = "#E8E6E1"; ctx.beginPath(); ctx.arc(px, py, 2.4, 0, Math.PI * 2); ctx.fill();
    // soft dark backing so the label reads over the traces
    ctx.fillStyle = "rgba(7,8,11,0.72)";
    ctx.beginPath(); ctx.roundRect(lx - 6, ey - 24, tw + 12, 44, 3); ctx.fill();
    ctx.strokeStyle = "rgba(232,230,225,0.85)"; ctx.beginPath(); ctx.moveTo(lx - 6, ey); ctx.lineTo(lx + tw + 6, ey); ctx.stroke();
    ctx.fillStyle = "#E8E6E1"; ctx.font = "500 12px 'JetBrains Mono', monospace"; ctx.fillText(title, lx, ey - 8);
    ctx.fillStyle = "#A9ADB5"; ctx.font = "11px Inter, sans-serif"; ctx.fillText(sub, lx, ey + 14);
    ctx.globalAlpha = 1;
  }
}
