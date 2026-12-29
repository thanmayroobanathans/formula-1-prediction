import { describe, expect, it } from "vitest";
import mini from "./fixtures/replay-mini.json";
import { deltaDecode, fmtGap, Replay, ReplayIndexSchema, ReplaySchema } from "./replay";

// replay-mini.json is written by pitwall/replay_data.py from the made-up race in
// tests/test_replay_data.py: 3 cars on a round track of radius 100 m, 60 s laps, car 3 stops after lap 3.
const file = ReplaySchema.parse(mini);
const rp = new Replay(file);

describe("replay file", () => {
  it("matches the schema the Python side writes", () => {
    expect(file.meta.id).toBe("2025-07");
    expect(ReplayIndexSchema.safeParse({ races: [{ id: "2025-07", name: "x", date: "2025-05-04", laps: 5, winner: "D1" }] }).success).toBe(true);
  });
  it("decodes deltas and holes", () => {
    expect(Array.from(deltaDecode([5, 1, -2, null, 7, 1]))).toEqual([5, 6, 4, NaN, 7, 8]);
  });
});

describe("Replay", () => {
  it("puts a car on the circle, between samples too", () => {
    for (const t of [10, 10.5, 77.3]) {
      const p = rp.position(1, t)!;
      const a = (2 * Math.PI * t) / 60;
      expect(Math.hypot(p[0], p[1])).toBeCloseTo(100, -0.5);
      expect(p[0]).toBeCloseTo(100 * Math.cos(a), -1);
    }
  });
  it("hides a retired car", () => {
    expect(rp.position(3, 100)).not.toBeNull();
    expect(rp.position(3, 260)).toBeNull();
  });
  it("counts laps", () => {
    expect(rp.lapOf(1, 0)).toBe(1);
    expect(rp.lapOf(1, 61)).toBe(2);
    expect(rp.lapOf(1, 299)).toBe(5);
    expect(rp.lapOf(1, 400)).toBe(5);
  });
  it("builds the leaderboard", () => {
    const f = rp.frame(130);
    expect(f.rows.map(r => r.code)).toEqual(["D1", "D2", "D3"]);
    expect(f.period).toBe("SC");
    expect(f.rows[0].tyre).toBe("H");
    expect(f.rows[1].gap).toBe(2);
    const late = rp.frame(270);
    expect(late.rows[2].out).toBe(true);
    expect(late.rows.slice(0, 2).every(r => !r.out)).toBe(true);
    expect(late.odds!["1"]).toBeGreaterThan(0.5);
  });
  it("shows the pit stop around the line", () => {
    expect(rp.frame(120).rows.find(r => r.n === 1)!.pitting).toBe(true);
    expect(rp.frame(60).rows.find(r => r.n === 1)!.pitting).toBe(false);
  });
  it("places the safety car up the road", () => {
    const sc = rp.safetyCar(1, 130)!;
    const lead = rp.position(1, 130)!;
    expect(Math.hypot(sc[0] - lead[0], sc[1] - lead[1])).toBeGreaterThan(50);
  });
  it("formats gaps", () => {
    expect(fmtGap(0, 1)).toBe("Leader");
    expect(fmtGap(2.04, 2)).toBe("+2.0");
    expect(fmtGap(-1, 9)).toBe("+1 lap");
    expect(fmtGap(-2, 9)).toBe("+2 laps");
  });
});
