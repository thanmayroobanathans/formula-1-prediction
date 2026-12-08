import { describe, expect, it } from "vitest";
import { heat } from "./data";
import { LatestSchema } from "./schema";
import { runSimulation } from "./sim";

describe("heat", () => {
  it("maps the four bands", () => {
    expect(heat(0.05)).toBe("#5B7A99");
    expect(heat(0.12)).toBe("#C9A464");
    expect(heat(0.2)).toBe("#F5A524");
    expect(heat(0.4)).toBe("#FF5A1F");
  });
});

describe("schema", () => {
  it("accepts a minimal latest.json and rejects bad probabilities", () => {
    const ok = { raceId: "x", raceName: "X", generatedAt: "now", drivers: [{ code: "VER", name: "Max", winProb: 0.4 }] };
    expect(LatestSchema.safeParse(ok).success).toBe(true);
    expect(LatestSchema.safeParse({ ...ok, drivers: [{ code: "VER", name: "Max", winProb: 4 }] }).success).toBe(false);
  });
});

describe("simulator", () => {
  const base = { laps: 50, runs: 400, seed: 1, pitLoss: 22, stints: [{ compound: "M" as const, laps: 25 }, { compound: "H" as const, laps: 25 }] };
  it("is deterministic for a seed and the median is bracketed by p10/p90", () => {
    const a = runSimulation(base);
    const b = runSimulation(base);
    expect(a.median).toEqual(b.median);
    const i = base.laps - 1;
    expect(a.p10[i]).toBeLessThanOrEqual(a.median[i]);
    expect(a.median[i]).toBeLessThanOrEqual(a.p90[i]);
  });
  it("a pit stop on worn softs beats staying out on them", () => {
    const stay = runSimulation({ ...base, stints: [{ compound: "S" as const, laps: 50 }] });
    const stop = runSimulation({ ...base, stints: [{ compound: "S" as const, laps: 18 }, { compound: "M" as const, laps: 32 }] });
    expect(stop.median[49]).toBeLessThan(stay.median[49]);
  });
});
