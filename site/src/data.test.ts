import { describe, expect, it } from "vitest";
import { raceStatus } from "./data";
import { LatestSchema } from "./schema";
import { runSimulation } from "./sim";

describe("raceStatus", () => {
  const latest = { raceId: "2026-23", raceName: "Abu Dhabi Grand Prix", raceDate: "2026-12-06", session: "quali", generatedAt: "2026-12-05T18:00:00Z", drivers: [] };
  it("is a live forecast before race day, naming the session", () => {
    const s = raceStatus(latest, new Date("2026-12-05T20:00:00Z"));
    expect(s.label).toBe("Race forecast");
    expect(s.detail).toContain("after qualifying");
  });
  it("says race day on the day", () => {
    expect(raceStatus(latest, new Date("2026-12-06T10:00:00Z")).label).toContain("race day");
  });
  it("is the final forecast once the race has been run", () => {
    expect(raceStatus(latest, new Date("2026-12-09T10:00:00Z")).label).toBe("Final forecast · race finished");
    expect(raceStatus(latest, new Date("2026-12-07T12:00:00Z")).label).toBe("Final forecast · race finished");
  });
  it("does not call a Saturday-night race finished before it starts (06:00 UTC next day)", () => {
    const vegas = { ...latest, raceDate: "2026-11-21" };
    expect(raceStatus(vegas, new Date("2026-11-22T03:00:00Z")).label).toBe("Race forecast · race day");
    expect(raceStatus(vegas, new Date("2026-11-22T11:59:00Z")).label).not.toContain("finished");
  });
  it("dates the forecast by when it was made, not when the file was rebuilt", () => {
    const s = raceStatus({ ...latest, forecastAt: "2026-12-05T14:10:00Z", generatedAt: "2026-12-06T06:17:00Z" }, new Date("2026-12-06T08:00:00Z"));
    expect(s.detail).toContain("Forecast made 5 Dec 2026, after qualifying");
  });
  it("works without a race date (older data)", () => {
    expect(raceStatus({ ...latest, raceDate: undefined }, new Date()).label).toBe("Race forecast");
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

describe("audit fixes", () => {
  const ok = { raceId: "x", raceName: "X", generatedAt: "2026-12-05T18:00:00Z", drivers: [{ code: "VER", name: "Max", winProb: 0.4 }] };
  it("drops a pdfUrl that is not http(s), without rejecting the forecast", () => {
    for (const bad of ["javascript:alert(1)", "JAVASCRIPT:alert(1)", " javascript:alert(1)", "data:text/html,<script>alert(1)</script>", "releases"]) {
      const r = LatestSchema.safeParse({ ...ok, pdfUrl: bad });
      expect(r.success).toBe(true);
      expect(r.success && r.data.pdfUrl).toBeUndefined();
    }
    const good = LatestSchema.parse({ ...ok, pdfUrl: "https://github.com/thanmayroobanathans/formula-1-prediction/releases" });
    expect(good.pdfUrl).toBe("https://github.com/thanmayroobanathans/formula-1-prediction/releases");
  });
  it("never shows 'Invalid Date' for a malformed raceDate or forecast time", () => {
    for (const raceDate of ["2026-13-45", "soon", ""]) {
      const parsed = LatestSchema.parse({ ...ok, raceDate });
      expect(parsed.raceDate).toBeUndefined();
      const raw = raceStatus({ ...ok, raceDate, generatedAt: "garbage" }, new Date());   // even if it skips the schema
      expect(raw.label).toBe("Race forecast");
      expect(raw.detail).not.toContain("Invalid");
    }
  });
});
