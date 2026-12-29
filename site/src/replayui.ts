/** Race replay section: track map, timing tower, playback and the lap-by-lap win chances.
 *  The files are about 1 MB each, so nothing loads until the section is near the screen. */
import { fmtGap, Replay, ReplayIndexSchema, ReplaySchema, type Frame, type ReplayIndex } from "./replay";

const BASE = import.meta.env.BASE_URL;
const TYRE: Record<string, string> = { S: "Soft", M: "Medium", H: "Hard", I: "Intermediate", W: "Wet", U: "Unknown" };
const FLAG: Record<string, string> = { SC: "Safety car", VSC: "Virtual safety car", RED: "Red flag" };
const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;

async function getJson(path: string): Promise<unknown> {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

/** Map to canvas: shift to the circuit centre (cx, cy), turn by (cos, sin), recentre (ox, oy), scale. */
interface View { scale: number; cx: number; cy: number; ox: number; oy: number; cos: number; sin: number; W: number; H: number }

export function initReplay(): void {
  const section = $("replay");
  if (!section) return;
  let started = false;
  const io = new IntersectionObserver(entries => {
    if (started || !entries.some(e => e.isIntersecting)) return;
    started = true;
    io.disconnect();
    void boot();
  }, { rootMargin: "600px 0px" });
  io.observe(section);
}

async function boot(): Promise<void> {
  const empty = $<HTMLParagraphElement>("rp-empty");
  const body = $("rp-body");
  let index: ReplayIndex;
  try {
    const parsed = ReplayIndexSchema.safeParse(await getJson("data/replays/index.json"));
    if (!parsed.success || !parsed.data.races.length) throw new Error("empty");
    index = parsed.data;
  } catch {
    empty.textContent = "No race replays have been built yet. They appear here after the replay workflow runs.";
    empty.hidden = false; body.hidden = true;
    return;
  }
  const select = $<HTMLSelectElement>("rp-race");
  for (const r of index.races) {
    const o = document.createElement("option");
    o.value = r.id;
    o.textContent = `${r.name} ${r.id.slice(0, 4)}`;
    select.append(o);
  }
  const player = new Player();
  const load = async (id: string): Promise<void> => {
    player.setLoading(true);
    try {
      const parsed = ReplaySchema.safeParse(await getJson(`data/replays/${encodeURIComponent(id)}.json`));
      if (!parsed.success) throw new Error("format");
      player.show(new Replay(parsed.data));
      empty.hidden = true;
    } catch {
      empty.textContent = "This replay could not be loaded. Pick another race or reload the page.";
      empty.hidden = false;
    } finally {
      player.setLoading(false);
    }
  };
  select.addEventListener("change", () => void load(select.value));
  await load(index.races[0].id);
}

class Player {
  private rp: Replay | null = null;
  private t = 0;
  private speed = 16;
  private playing = false;
  private visible = true;
  private last = 0;
  private raf = 0;
  private follow: number | null = null;
  private lastBoard = "";
  private lastBoardAt = 0;
  private view: View | null = null;
  private road: Path2D | null = null;
  private frameNow: Frame | null = null;

  private map = $<HTMLCanvasElement>("rp-map");
  private odds = $<HTMLCanvasElement>("rp-odds");
  private play = $<HTMLButtonElement>("rp-play");
  private scrub = $<HTMLInputElement>("rp-time");
  private lapText = $<HTMLParagraphElement>("rp-lap");
  private flag = $<HTMLParagraphElement>("rp-flag");
  private rows = $<HTMLTableSectionElement>("rp-rows");
  private credit = $<HTMLParagraphElement>("rp-credit");
  private msg = $<HTMLParagraphElement>("rp-msg");
  private gapNote = $<HTMLParagraphElement>("rp-gap-note");

  constructor() {
    this.play.addEventListener("click", () => this.setPlaying(!this.playing));
    for (const b of document.querySelectorAll<HTMLButtonElement>("#rp-speed button")) {
      b.addEventListener("click", () => {
        this.speed = Number(b.dataset.speed);
        for (const o of document.querySelectorAll<HTMLButtonElement>("#rp-speed button")) o.setAttribute("aria-pressed", String(o === b));
      });
    }
    this.scrub.addEventListener("input", () => { this.t = Number(this.scrub.value); this.draw(true); });
    this.rows.addEventListener("click", e => {
      const btn = (e.target as HTMLElement).closest<HTMLButtonElement>("button[data-n]");
      if (!btn) return;
      const n = Number(btn.dataset.n);
      this.follow = this.follow === n ? null : n;
      this.draw(true);
    });
    new ResizeObserver(() => { this.view = null; this.draw(true); }).observe(this.map);
    new ResizeObserver(() => this.drawOdds()).observe(this.odds);
    new MutationObserver(() => { this.road = null; this.draw(true); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    // stop the loop while the section is off screen (keeps the rest of the page smooth)
    new IntersectionObserver(es => {
      this.visible = es.some(e => e.isIntersecting);
      if (this.visible && this.playing) this.loop();
    }).observe($("replay"));
  }

  setLoading(on: boolean): void { $("rp-body").setAttribute("aria-busy", String(on)); }

  show(rp: Replay): void {
    this.rp = rp;
    this.view = null; this.road = null; this.follow = null; this.lastBoard = "";
    this.t = rp.lapStart(1);
    this.scrub.max = String(Math.ceil(rp.duration));
    this.scrub.value = String(this.t);
    this.credit.textContent = rp.file.meta.credit;
    const cover = rp.file.meta.mapCoverage ?? 1;
    this.gapNote.hidden = cover >= 0.8;
    this.gapNote.textContent = `OpenF1 has car positions for only ${Math.round(cover * 100)}% of this race, so cars drop off the map for part of it. The running order, gaps, tyres and win chances are complete.`;
    this.setPlaying(false);
    this.draw(true);
  }

  private setPlaying(on: boolean): void {
    if (on && this.rp && this.t >= this.rp.duration - 1) this.t = 0; // replay from the start
    this.playing = on;
    this.play.textContent = on ? "Pause" : "Play";
    this.play.setAttribute("aria-pressed", String(on));
    if (on) { this.last = performance.now(); this.loop(); }
  }

  private loop(): void {
    cancelAnimationFrame(this.raf);
    const tick = (now: number): void => {
      if (!this.playing || !this.visible || !this.rp) return;
      const dt = Math.min((now - this.last) / 1000, 0.25);
      this.last = now;
      this.t = Math.min(this.t + dt * this.speed, this.rp.duration);
      this.scrub.value = String(Math.round(this.t));
      this.draw(false);
      if (this.t >= this.rp.duration) { this.setPlaying(false); return; }
      this.raf = requestAnimationFrame(tick);
    };
    this.last = performance.now();
    this.raf = requestAnimationFrame(tick);
  }

  private colours(): Record<string, string> {
    const css = getComputedStyle(document.documentElement);
    const c = (v: string): string => css.getPropertyValue(v).trim();
    return { text: c("--text"), muted: c("--muted"), line: c("--line"), bg: c("--bg"), surface: c("--surface"),
      best: c("--best"), field: c("--field-line"), medium: c("--medium"), soft: c("--soft"), font: c("--font") };
  }

  private fit(W: number, H: number): View | null {
    const rp = this.rp;
    if (!rp || rp.track.length < 3) return null;
    // turn the circuit so its long side runs across the canvas
    let mx = 0, my = 0;
    for (const [x, y] of rp.track) { mx += x; my += y; }
    mx /= rp.track.length; my /= rp.track.length;
    let sxx = 0, syy = 0, sxy = 0;
    for (const [x, y] of rp.track) { sxx += (x - mx) ** 2; syy += (y - my) ** 2; sxy += (x - mx) * (y - my); }
    const ang = 0.5 * Math.atan2(2 * sxy, sxx - syy);
    const cos = Math.cos(-ang), sin = Math.sin(-ang);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const [x, y] of rp.track) {
      const rx = (x - mx) * cos - (y - my) * sin, ry = (x - mx) * sin + (y - my) * cos;
      x0 = Math.min(x0, rx); x1 = Math.max(x1, rx); y0 = Math.min(y0, ry); y1 = Math.max(y1, ry);
    }
    const pad = 28;
    const scale = Math.min((W - 2 * pad) / Math.max(x1 - x0, 1), (H - 2 * pad) / Math.max(y1 - y0, 1));
    return { scale, cx: mx, cy: my, ox: (x0 + x1) / 2, oy: (y0 + y1) / 2, cos, sin, W, H };
  }

  private toScreen(v: View, x: number, y: number): [number, number] {
    const rx = (x - v.cx) * v.cos - (y - v.cy) * v.sin - v.ox;
    const ry = (x - v.cx) * v.sin + (y - v.cy) * v.cos - v.oy;
    return [v.W / 2 + rx * v.scale, v.H / 2 - ry * v.scale]; // map y points up, canvas y down
  }

  private draw(force: boolean): void {
    const rp = this.rp;
    if (!rp) return;
    const canvas = this.map, ctx = canvas.getContext("2d")!;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const W = canvas.clientWidth, H = canvas.clientHeight;
    if (!W || !H) return;
    const bw = Math.round(W * dpr), bh = Math.round(H * dpr);
    if (canvas.width !== bw || canvas.height !== bh) { canvas.width = bw; canvas.height = bh; this.view = null; }
    if (!this.view) { this.view = this.fit(W, H); this.road = null; }
    const v = this.view;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const col = this.colours();
    const f = rp.frame(this.t);
    this.frameNow = f;
    if (v) {
      if (!this.road) {
        this.road = new Path2D();
        rp.track.forEach(([x, y], i) => { const [sx, sy] = this.toScreen(v, x, y); if (i) this.road!.lineTo(sx, sy); else this.road!.moveTo(sx, sy); });
        this.road.closePath();
      }
      ctx.lineJoin = "round"; ctx.lineCap = "round";
      ctx.strokeStyle = f.period ? (f.period === "RED" ? col.soft : col.medium) : col.line;
      ctx.globalAlpha = f.period ? 0.45 : 1;
      ctx.lineWidth = 12; ctx.stroke(this.road);
      ctx.globalAlpha = 1;
      ctx.strokeStyle = col.field; ctx.lineWidth = 1; ctx.stroke(this.road);
      // start / finish line
      const [ax, ay] = this.toScreen(v, ...rp.track[0]), [bx, by] = this.toScreen(v, ...rp.track[1]);
      const nx = -(by - ay), ny = bx - ax, nl = Math.hypot(nx, ny) || 1;
      ctx.strokeStyle = col.text; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(ax + (nx / nl) * 9, ay + (ny / nl) * 9); ctx.lineTo(ax - (nx / nl) * 9, ay - (ny / nl) * 9); ctx.stroke();

      // cars, back markers first so the leaders are drawn on top
      ctx.font = `700 12px ${col.font}`; ctx.textBaseline = "middle";
      const running = f.rows.filter(r => !r.out);
      const want = new Set([running[0]?.n, running[1]?.n, running[2]?.n, this.follow]);
      for (let i = running.length - 1; i >= 0; i--) {
        const r = running[i];
        const p = rp.position(r.n, this.t);
        if (!p) continue;
        const [sx, sy] = this.toScreen(v, p[0], p[1]);
        const followed = this.follow === r.n;
        if (followed) { ctx.strokeStyle = col.best; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(sx, sy, 11, 0, Math.PI * 2); ctx.stroke(); }
        ctx.fillStyle = r.colour; ctx.strokeStyle = col.bg; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(sx, sy, 6, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      }
      // labels last, leaders first; one that would sit on another is left out
      const placed: [number, number][] = [];
      ctx.fillStyle = col.text; ctx.textAlign = "left";
      for (const r of [...running].sort((a, b) => Number(b.n === this.follow) - Number(a.n === this.follow))) {
        if (!want.has(r.n)) continue;
        const p = rp.position(r.n, this.t);
        if (!p) continue;
        const [sx, sy] = this.toScreen(v, p[0], p[1]);
        const w = ctx.measureText(r.code).width;
        const lx = sx + 10 + w > W - 4 ? sx - 10 - w : sx + 10; // flip left at the right edge
        const ly = Math.max(sy - 10, 10);
        if (placed.some(([x, y]) => Math.abs(x - lx) < 34 && Math.abs(y - ly) < 14)) continue;
        placed.push([lx, ly]);
        ctx.fillText(r.code, lx, ly);
      }
      if (f.period === "SC" && running.length) {
        const sc = rp.safetyCar(running[0].n, this.t);
        if (sc) {
          const [sx, sy] = this.toScreen(v, sc[0], sc[1]);
          ctx.fillStyle = col.medium; ctx.beginPath(); ctx.roundRect(sx - 13, sy - 8, 26, 16, 4); ctx.fill();
          ctx.fillStyle = "#111418"; ctx.textAlign = "center"; ctx.font = `800 11px ${col.font}`; ctx.fillText("SC", sx, sy + 0.5);
        }
      }
    }
    const message = rp.messageAt(this.t);
    if (this.msg.textContent !== (message ?? "")) this.msg.textContent = message ?? "";
    this.flag.hidden = !f.period;
    if (f.period) { this.flag.textContent = FLAG[f.period]; this.flag.dataset.kind = f.period; }
    const total = rp.file.meta.laps;
    const lapLabel = this.t >= rp.duration - 25 ? `Finished, ${total} laps` : `Lap ${f.lap} of ${total}`;
    if (this.lapText.textContent !== lapLabel) this.lapText.textContent = lapLabel;
    this.scrub.setAttribute("aria-valuetext", lapLabel);
    canvas.setAttribute("aria-label", `Track map of ${rp.file.meta.name}, ${lapLabel.toLowerCase()}. Leader: ${f.rows[0]?.code ?? "none"}.`);
    const now = performance.now();
    if (force || now - this.lastBoardAt > 250) { this.lastBoardAt = now; this.board(f); this.drawOdds(); }
  }

  private board(f: Frame): void {
    const key = f.rows.map(r => `${r.n}:${r.pos}:${r.gap}:${r.tyre}:${r.tyreAge}:${r.out}:${r.pitting}`).join("|") + `|${this.follow}`;
    if (key === this.lastBoard) return;
    this.lastBoard = key;
    const odds = f.odds ?? {};
    this.rows.replaceChildren(...f.rows.map((r, i) => {
      const tr = document.createElement("tr");
      const tyre = r.tyre in TYRE ? r.tyre : "U";
      if (this.follow === r.n) tr.className = "followed";
      const p = odds[String(r.n)] ?? 0;
      const gap = r.out ? "Out" : r.pitting ? "In pit" : fmtGap(r.gap, i + 1);
      tr.innerHTML = `<td>${r.out ? "" : i + 1}</td>
        <th scope="row"><button type="button" class="rp-driver" data-n="${r.n}" aria-pressed="${this.follow === r.n}"><span class="swatch"></span><span class="code"></span></button></th>
        <td class="num gap"></td>
        <td class="tyre"><span class="cmp" data-c="${tyre}" title="${TYRE[tyre]}"></span><span class="age"></span></td>
        <td class="num win"></td>`;
      (tr.querySelector(".swatch") as HTMLElement).style.background = r.colour;
      (tr.querySelector(".code") as HTMLElement).textContent = r.code;
      (tr.querySelector(".gap") as HTMLElement).textContent = gap;
      const cmp = tr.querySelector(".cmp") as HTMLElement;
      cmp.textContent = tyre === "U" ? "?" : tyre;
      cmp.setAttribute("aria-label", `${TYRE[tyre]} tyre`);
      (tr.querySelector(".age") as HTMLElement).textContent = r.out ? "" : String(r.tyreAge);
      (tr.querySelector(".win") as HTMLElement).textContent = r.out ? "" : p >= 0.995 ? ">99%" : p >= 0.005 ? `${Math.round(p * 100)}%` : "<1%";
      return tr;
    }));
  }

  private drawOdds(): void {
    const rp = this.rp, canvas = this.odds;
    if (!rp) return;
    const ctx = canvas.getContext("2d")!;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const W = canvas.clientWidth, H = canvas.clientHeight;
    if (!W || !H) return;
    const bw = Math.round(W * dpr), bh = Math.round(H * dpr);
    if (canvas.width !== bw || canvas.height !== bh) { canvas.width = bw; canvas.height = bh; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const col = this.colours();
    const series = rp.file.odds;
    if (!series.length) return;
    const total = rp.file.meta.laps;
    const pad = { l: 40, r: 48, t: 10, b: 24 };
    const x = (lap: number): number => pad.l + ((lap - 1) / Math.max(total - 1, 1)) * (W - pad.l - pad.r);
    const y = (p: number): number => H - pad.b - p * (H - pad.t - pad.b);
    ctx.font = `12px ${col.font}`; ctx.fillStyle = col.muted; ctx.strokeStyle = col.line; ctx.lineWidth = 1;
    ctx.textAlign = "right"; ctx.textBaseline = "middle";
    for (const p of [0, 0.5, 1]) { ctx.beginPath(); ctx.moveTo(pad.l, y(p)); ctx.lineTo(W - pad.r, y(p)); ctx.stroke(); ctx.fillText(`${p * 100}%`, pad.l - 6, y(p)); }
    ctx.textAlign = "center"; ctx.textBaseline = "top";
    const tickEvery = total > 40 ? 10 : 5;
    for (let l = tickEvery; l <= total; l += tickEvery) ctx.fillText(String(l), x(l), H - pad.b + 6);
    // the drivers who ever had at least a 10% chance (at most five), plus the followed one
    const peak = new Map<number, number>();
    for (const [, , p] of series) for (const [k, v] of Object.entries(p)) peak.set(Number(k), Math.max(peak.get(Number(k)) ?? 0, v));
    const shown = [...peak.entries()].filter(([, v]) => v >= 0.1).sort((a, b) => b[1] - a[1]).slice(0, 5).map(([n]) => n);
    if (this.follow !== null && !shown.includes(this.follow)) shown.push(this.follow);
    const nowLap = this.frameNow?.lap ?? 1;
    const seenTeams = new Set<string>();
    const labels: [number, string, string][] = [];
    for (const n of shown) {
      const d = rp.file.drivers.find(dd => dd.n === n);
      if (!d) continue;
      ctx.strokeStyle = d.colour;
      ctx.lineWidth = this.follow === n ? 3.5 : 2;
      ctx.setLineDash(seenTeams.has(d.team) ? [5, 4] : []); // the second car of a team is dashed
      seenTeams.add(d.team);
      ctx.beginPath();
      let lastY = y(0);
      for (const [lap, , p] of series) {
        if (lap > nowLap) break;
        const yy = y(p[String(n)] ?? 0);
        if (lap === series[0][0]) ctx.moveTo(x(lap), yy); else ctx.lineTo(x(lap), yy);
        lastY = yy;
      }
      ctx.stroke();
      labels.push([lastY, d.code, d.colour]);
    }
    ctx.setLineDash([]);
    // labels at the right end, pushed apart so they never overlap
    labels.sort((a, b) => a[0] - b[0]);
    for (let i = 1; i < labels.length; i++) labels[i][0] = Math.max(labels[i][0], labels[i - 1][0] + 14);
    const over = labels.length ? labels[labels.length - 1][0] - (H - pad.b - 4) : 0;
    if (over > 0) for (const l of labels) l[0] -= over; // keep the lowest label above the axis
    ctx.textAlign = "left"; ctx.textBaseline = "middle"; ctx.font = `700 12px ${col.font}`; ctx.fillStyle = col.text;
    const lx = Math.min(x(nowLap) + 8, W - pad.r + 6);
    for (const [yy, code] of labels) ctx.fillText(code, lx, yy);
    ctx.strokeStyle = col.muted; ctx.lineWidth = 1; ctx.setLineDash([2, 3]);
    ctx.beginPath(); ctx.moveTo(x(nowLap), pad.t); ctx.lineTo(x(nowLap), H - pad.b); ctx.stroke();
    ctx.setLineDash([]);
  }
}
