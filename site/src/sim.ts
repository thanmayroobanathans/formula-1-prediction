/** Pure race-strategy Monte Carlo (runs in a Web Worker, unit-tested in Node). */
export type Compound = "S" | "M" | "H" | "W";
export interface Stint { compound: Compound; laps: number }
export interface SimInput { laps: number; runs: number; seed: number; pitLoss: number; stints: Stint[] }
export interface SimResult {
  laps: number;
  runs: number;
  /** cumulative time vs a flat reference pace, seconds; row-major [run][lap], first `drawn` runs only */
  traces: Float32Array;
  drawn: number;
  median: Float32Array;
  p10: Float32Array;
  p90: Float32Array;
  finishMedian: number; // seconds over the reference race time
  finishSpread: number; // p90 - p10 at the flag
  scShare: number; // share of runs with a safety car
}

const BASE = 90; // reference lap, s
// offset vs reference, linear wear/lap, extra wear/lap after the cliff, cliff lap
const TYRE: Record<Compound, { off: number; wear: number; cliffWear: number; cliff: number }> = {
  S: { off: -0.9, wear: 0.075, cliffWear: 0.35, cliff: 14 },
  M: { off: 0, wear: 0.045, cliffWear: 0.3, cliff: 26 },
  H: { off: 0.55, wear: 0.028, cliffWear: 0.25, cliff: 42 },
  W: { off: 4.5, wear: 0.02, cliffWear: 0.2, cliff: 40 }, // wet tyre on a dry track: slow
};
const FUEL_GAIN = 0.032; // s/lap lighter

function mulberry32(a: number): () => number {
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function quantile(sorted: Float32Array, q: number): number {
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.min(lo + 1, sorted.length - 1);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

export function runSimulation(inp: SimInput, maxDrawn = 400): SimResult {
  const { laps, runs, pitLoss } = inp;
  const rnd = mulberry32(inp.seed);
  const gauss = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(2 * Math.PI * rnd());
  // pit laps: end of each stint but the last
  const plan: { stintIdx: number; startLap: number }[] = [];
  let cursor = 0;
  inp.stints.forEach((s, i) => { plan.push({ stintIdx: i, startLap: cursor }); cursor += s.laps; });
  const drawn = Math.min(runs, maxDrawn);
  const traces = new Float32Array(drawn * laps);
  const cols: Float32Array[] = Array.from({ length: laps }, () => new Float32Array(runs));
  let sc = 0;

  for (let r = 0; r < runs; r++) {
    const hasSC = rnd() < 0.35;
    const scStart = Math.floor(8 + rnd() * Math.max(1, laps - 16));
    const scLaps = 4;
    if (hasSC) sc++;
    let cum = 0;
    for (let lap = 0; lap < laps; lap++) {
      let k = plan.length - 1;
      while (k > 0 && lap < plan[k].startLap) k--;
      const st = inp.stints[plan[k].stintIdx];
      const age = lap - plan[k].startLap;
      const t = TYRE[st.compound];
      const underSC = hasSC && lap >= scStart && lap < scStart + scLaps;
      let lapT = BASE + t.off + t.wear * age + (age > t.cliff ? t.cliffWear * (age - t.cliff) : 0)
        - FUEL_GAIN * lap + gauss() * 0.35;
      // a safety car slows the whole field, so it is not a loss against the field: neutral lap, little tyre wear
      if (underSC) lapT = BASE + t.off * 0.3;
      if (age === 0 && lap > 0) lapT += underSC ? pitLoss * 0.45 : pitLoss; // in-lap of the new stint
      cum += lapT - BASE;
      cols[lap][r] = cum;
      if (r < drawn) traces[r * laps + lap] = cum;
    }
  }
  const median = new Float32Array(laps), p10 = new Float32Array(laps), p90 = new Float32Array(laps);
  for (let lap = 0; lap < laps; lap++) {
    const sorted = cols[lap].slice().sort();
    median[lap] = quantile(sorted, 0.5);
    p10[lap] = quantile(sorted, 0.1);
    p90[lap] = quantile(sorted, 0.9);
  }
  return {
    laps, runs, traces, drawn, median, p10, p90,
    finishMedian: median[laps - 1],
    finishSpread: p90[laps - 1] - p10[laps - 1],
    scShare: sc / runs,
  };
}
