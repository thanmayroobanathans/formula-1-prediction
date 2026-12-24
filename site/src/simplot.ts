/** Strategy chart (canvas 2D): sample traces, the P10–P90 band, the median and pit-stop markers. */
import type { SimResult } from "./sim";

export interface PlotMeta { pitLaps: number[] }

const PAD = { l: 44, r: 12, t: 12, b: 28 };

export class SimPlot {
  private ctx: CanvasRenderingContext2D;
  private res: SimResult | null = null;
  private meta: PlotMeta = { pitLaps: [] };
  private lastW = 0;
  private lastH = 0;

  constructor(private canvas: HTMLCanvasElement) {
    this.ctx = canvas.getContext("2d")!;
    // Repaint only when the drawn size really changes. The canvas has a fixed CSS height, so
    // resizing its pixel buffer can never feed back into the layout (that loop made it jump).
    new ResizeObserver(() => {
      const w = canvas.clientWidth, h = canvas.clientHeight;
      if (w === this.lastW && h === this.lastH) return;
      this.lastW = w; this.lastH = h;
      this.paint();
    }).observe(canvas);
    // repaint when the theme changes the colours
    new MutationObserver(() => this.paint()).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  }

  show(res: SimResult, meta: PlotMeta): void {
    this.res = res; this.meta = meta;
    this.paint();
  }

  private paint(): void {
    const { canvas, ctx } = this;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const W = canvas.clientWidth, H = canvas.clientHeight;
    if (!W || !H) return;
    const bw = Math.round(W * dpr), bh = Math.round(H * dpr);
    if (canvas.width !== bw || canvas.height !== bh) { canvas.width = bw; canvas.height = bh; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const css = getComputedStyle(document.documentElement);
    const col = (v: string): string => css.getPropertyValue(v).trim();
    const res = this.res;
    if (!res) return;

    const n = res.laps;
    let hi = 0;
    for (let i = 0; i < n; i++) hi = Math.max(hi, res.p90[i]);
    hi = Math.max(10, Math.ceil(hi / 10) * 10);
    const x = (lap: number): number => PAD.l + (lap / (n - 1)) * (W - PAD.l - PAD.r);
    const y = (s: number): number => H - PAD.b - (s / hi) * (H - PAD.t - PAD.b);

    // grid + axis labels
    ctx.font = `12px ${col("--font")}`;
    ctx.fillStyle = col("--muted"); ctx.strokeStyle = col("--line"); ctx.lineWidth = 1;
    ctx.textAlign = "right"; ctx.textBaseline = "middle";
    for (let s = 0; s <= hi; s += hi / 4) {
      ctx.beginPath(); ctx.moveTo(PAD.l, y(s)); ctx.lineTo(W - PAD.r, y(s)); ctx.stroke();
      ctx.fillText(`${Math.round(s)} s`, PAD.l - 6, y(s));
    }
    ctx.textAlign = "center"; ctx.textBaseline = "top";
    for (const lap of [1, Math.round(n / 2), n]) {
      ctx.textAlign = lap === 1 ? "left" : lap === n ? "right" : "center";
      ctx.fillText(`Lap ${lap}`, x(lap - 1), H - PAD.b + 8);
    }

    // pit stops
    ctx.setLineDash([4, 4]); ctx.strokeStyle = col("--muted");
    for (const p of this.meta.pitLaps) { ctx.beginPath(); ctx.moveTo(x(p), PAD.t); ctx.lineTo(x(p), H - PAD.b); ctx.stroke(); }
    ctx.setLineDash([]);

    // sample traces
    ctx.strokeStyle = col("--best"); ctx.globalAlpha = 0.08;
    for (let r = 0; r < Math.min(res.drawn, 120); r++) {
      ctx.beginPath();
      for (let i = 0; i < n; i++) { const v = res.traces[r * n + i]; if (i) ctx.lineTo(x(i), y(v)); else ctx.moveTo(x(i), y(v)); }
      ctx.stroke();
    }
    // P10–P90 band
    ctx.globalAlpha = 0.18; ctx.fillStyle = col("--best");
    ctx.beginPath();
    for (let i = 0; i < n; i++) ctx.lineTo(x(i), y(res.p90[i]));
    for (let i = n - 1; i >= 0; i--) ctx.lineTo(x(i), y(res.p10[i]));
    ctx.closePath(); ctx.fill();
    // median
    ctx.globalAlpha = 1; ctx.lineWidth = 2.5; ctx.strokeStyle = col("--best");
    ctx.beginPath();
    for (let i = 0; i < n; i++) { if (i) ctx.lineTo(x(i), y(res.median[i])); else ctx.moveTo(x(i), y(res.median[i])); }
    ctx.stroke();
  }
}
