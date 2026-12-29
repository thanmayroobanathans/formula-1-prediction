/** Race replay model: decodes a replay file (pitwall/replay_data.py) and answers
 *  "where is everyone at time t?". No DOM here, so it is unit tested. */
import { z } from "zod";

const cell = z.number().nullable();
export const ReplaySchema = z.object({
  version: z.literal(1),
  meta: z.object({
    id: z.string(), year: z.number(), round: z.number(), name: z.string(), circuit: z.string(),
    date: z.string(), laps: z.number(), duration: z.number(), step: z.number(), gapStep: z.number(),
    winner: z.number().nullable(), oddsLogLoss: z.number().nullable().optional(), mapCoverage: z.number().optional(), credit: z.string(),
  }),
  drivers: z.array(z.object({ n: z.number(), code: z.string(), name: z.string(), team: z.string(), colour: z.string() })),
  track: z.array(z.number()),
  cars: z.record(z.string(), z.object({ x: z.array(cell), y: z.array(cell) })),
  laps: z.record(z.string(), z.array(z.number())),
  order: z.array(z.tuple([z.number(), z.number(), z.number()])),
  gaps: z.record(z.string(), z.array(cell)),
  tyres: z.record(z.string(), z.array(z.tuple([z.number(), z.number(), z.string(), z.number()]))),
  pits: z.array(z.tuple([z.number(), z.number(), cell])),
  periods: z.array(z.tuple([z.number(), z.number(), z.enum(["SC", "VSC", "RED"])])),
  messages: z.array(z.tuple([z.number(), cell, z.string()])),
  odds: z.array(z.tuple([z.number(), z.number(), z.record(z.string(), z.number())])),
});
export type ReplayFile = z.infer<typeof ReplaySchema>;

export const ReplayIndexSchema = z.object({
  races: z.array(z.object({ id: z.string(), name: z.string(), date: z.string(), laps: z.number(), winner: z.string().nullable() })),
  credit: z.string().optional(),
});
export type ReplayIndex = z.infer<typeof ReplayIndexSchema>;

/** First value and the value after a null are absolute; the others are changes. NaN = hidden. */
export function deltaDecode(values: (number | null)[]): Float32Array {
  const out = new Float32Array(values.length);
  let prev: number | null = null;
  for (let i = 0; i < values.length; i++) {
    const v = values[i];
    if (v === null) { out[i] = NaN; prev = null; continue; }
    prev = prev === null ? v : prev + v;
    out[i] = prev;
  }
  return out;
}

export interface Row {
  n: number; code: string; colour: string; team: string; pos: number;
  lap: number; gap: number | null; tyre: string; tyreAge: number; out: boolean; pitting: boolean;
}
export interface Frame { lap: number; period: "SC" | "VSC" | "RED" | null; rows: Row[]; odds: Record<string, number> | null }

/** Catmull-Rom between samples i and i+1 (the 1 s samples would cut corners if joined straight). */
function spline(a: Float32Array, i: number, f: number): number {
  const p1 = a[i], p2 = a[i + 1];
  if (Number.isNaN(p1) || Number.isNaN(p2) || p2 === undefined) return Number.isNaN(p1) ? NaN : p1;
  const p0 = Number.isNaN(a[i - 1] ?? NaN) ? p1 : a[i - 1];
  const p3 = Number.isNaN(a[i + 2] ?? NaN) ? p2 : a[i + 2];
  const f2 = f * f, f3 = f2 * f;
  return 0.5 * (2 * p1 + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f2 + (-p0 + 3 * p1 - 3 * p2 + p3) * f3);
}

/** Index of the last element of a sorted list that is <= t (-1 if none). */
function lastAtOrBefore(sorted: ArrayLike<number>, t: number): number {
  let lo = 0, hi = sorted.length - 1, ans = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (sorted[mid] <= t) { ans = mid; lo = mid + 1; } else hi = mid - 1;
  }
  return ans;
}

export class Replay {
  readonly cars = new Map<number, { x: Float32Array; y: Float32Array }>();
  readonly track: [number, number][];
  /** distance along the track outline, for placing the safety car ahead of the leader */
  readonly trackDist: number[];
  private orderTimes: number[];
  private oddsTimes: number[];

  constructor(readonly file: ReplayFile) {
    for (const [n, c] of Object.entries(file.cars)) this.cars.set(Number(n), { x: deltaDecode(c.x), y: deltaDecode(c.y) });
    this.track = [];
    for (let i = 0; i + 1 < file.track.length; i += 2) this.track.push([file.track[i], file.track[i + 1]]);
    this.trackDist = [0];
    for (let i = 1; i < this.track.length; i++) {
      const [ax, ay] = this.track[i - 1], [bx, by] = this.track[i];
      this.trackDist.push(this.trackDist[i - 1] + Math.hypot(bx - ax, by - ay));
    }
    this.orderTimes = file.order.map(o => o[0]);
    this.oddsTimes = file.odds.map(o => o[1]);
  }

  get duration(): number { return this.file.meta.duration; }

  /** Map position of one car at time t, or null while it is hidden (retired, no signal). */
  position(n: number, t: number): [number, number] | null {
    const c = this.cars.get(n);
    if (!c) return null;
    const s = t / this.file.meta.step;
    const i = Math.max(0, Math.min(Math.floor(s), c.x.length - 1));
    const f = Math.min(Math.max(s - i, 0), 1);
    const x = spline(c.x, i, f), y = spline(c.y, i, f);
    return Number.isNaN(x) || Number.isNaN(y) ? null : [x, y];
  }

  lapOf(n: number, t: number): number {
    const starts = this.file.laps[String(n)];
    if (!starts) return 0;
    // the last entry is the end of the final lap, not a lap start
    const k = lastAtOrBefore(starts.slice(0, -1), t);
    return Math.max(1, Math.min(k + 1, this.file.meta.laps));
  }

  periodAt(t: number): "SC" | "VSC" | "RED" | null {
    for (const [a, b, kind] of this.file.periods) if (t >= a && t < b) return kind;
    return null;
  }

  /** Everything the leaderboard needs at time t. */
  frame(t: number): Frame {
    const pos = new Map<number, number>();
    const k = lastAtOrBefore(this.orderTimes, t);
    for (let i = 0; i <= k; i++) pos.set(this.file.order[i][1], this.file.order[i][2]);
    const gi = Math.max(0, Math.floor(t / this.file.meta.gapStep));
    const winnerEnds = this.file.laps[String(this.file.meta.winner)] ?? [this.duration];
    const finish = winnerEnds[winnerEnds.length - 1];
    const rows: Row[] = this.file.drivers.map(d => {
      const ends = this.file.laps[String(d.n)] ?? [0];
      const lastEnd = ends[ends.length - 1];
      const lap = this.lapOf(d.n, t);
      const out = t > lastEnd + 10 && lastEnd < finish - 5;
      const stints = this.file.tyres[String(d.n)] ?? [];
      const st = stints.find(s => lap >= s[0] && lap <= s[1]) ?? stints[stints.length - 1];
      const gaps = this.file.gaps[String(d.n)] ?? [];
      const gap = gaps[Math.min(gi, gaps.length - 1)] ?? null;
      // in the pit lane: around the line crossing that ends the lap of a pit stop
      const pitting = this.file.pits.some(p => {
        if (p[0] !== d.n || ends.length <= p[1]) return false;
        const half = (p[2] ?? 22) / 2;
        return Math.abs(t - ends[p[1]]) <= half;
      });
      return {
        n: d.n, code: d.code, colour: d.colour, team: d.team, pos: pos.get(d.n) ?? 99, lap, gap,
        tyre: st ? st[2] : "U", tyreAge: st ? st[3] + Math.max(0, lap - st[0]) : 0, out, pitting,
      };
    });
    // retired cars drop to the back, keeping the order in which they stopped
    rows.sort((a, b) => Number(a.out) - Number(b.out) || a.pos - b.pos);
    const leaderLap = rows.length ? rows[0].lap : 0;
    const oi = lastAtOrBefore(this.oddsTimes, t);
    return { lap: leaderLap, period: this.periodAt(t), rows, odds: oi >= 0 ? this.file.odds[oi][2] : null };
  }

  /** Where the safety car would be: about `ahead` metres up the road from the leader. */
  safetyCar(leader: number, t: number, ahead = 500): [number, number] | null {
    const p = this.position(leader, t);
    if (!p || this.track.length < 10) return null;
    let best = 0, bestD = Infinity;
    for (let i = 0; i < this.track.length; i++) {
      const d = (this.track[i][0] - p[0]) ** 2 + (this.track[i][1] - p[1]) ** 2;
      if (d < bestD) { bestD = d; best = i; }
    }
    const lapLen = this.trackDist[this.trackDist.length - 1];
    const goal = (this.trackDist[best] + ahead) % lapLen;
    let j = lastAtOrBefore(this.trackDist, goal);
    j = Math.max(0, Math.min(j, this.track.length - 1));
    return this.track[j];
  }

  /** The race-control message shown at time t: the latest one from the last `keep` seconds. */
  messageAt(t: number, keep = 40): string | null {
    let out: string | null = null;
    for (const [when, , text] of this.file.messages) {
      if (when > t) break;
      if (t - when <= keep) out = text;
    }
    return out;
  }

  /** Time of the start of lap `lap` for the leader (for the lap scrubber). */
  lapStart(lap: number): number {
    let best = Infinity;
    for (const starts of Object.values(this.file.laps)) if (starts.length > lap) best = Math.min(best, starts[lap - 1]);
    return Number.isFinite(best) ? best : 0;
  }
}

export const fmtGap = (g: number | null, pos: number): string => {
  if (pos === 1) return "Leader";
  if (g === null) return "";
  if (g < 0) return `+${-g} lap${g === -1 ? "" : "s"}`;
  return `+${g.toFixed(1)}`;
};
