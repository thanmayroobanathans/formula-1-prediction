import type { ZodType } from "zod";
import { DossierSchema, LatestSchema, type Dossier, type Latest } from "./schema";

export type Loaded<T> = { ok: true; data: T } | { ok: false; reason: string };

const BASE = import.meta.env.BASE_URL;

async function load<T>(path: string, schema: ZodType<T>): Promise<Loaded<T>> {
  try {
    const res = await fetch(`${BASE}${path}`, { cache: "no-cache" });
    if (!res.ok) return { ok: false, reason: `${path} not found (HTTP ${res.status})` };
    const parsed = schema.safeParse(await res.json());
    if (!parsed.success) return { ok: false, reason: `${path} is not in the expected format` };
    return { ok: true, data: parsed.data };
  } catch {
    return { ok: false, reason: `${path} could not be loaded` };
  }
}

export const loadLatest = (): Promise<Loaded<Latest>> =>
  load("data/predictions/latest.json", LatestSchema);

export const loadDossier = (raceId: string): Promise<Loaded<Dossier>> =>
  load(`data/dossiers/${encodeURIComponent(raceId)}.json`, DossierSchema);

const SESSION: Record<string, string> = { pre: "before the weekend", practice: "after practice", quali: "after qualifying" };
/** "6 Dec 2026", or null when the text is not a real date (never "Invalid Date" on the page). */
const day = (iso: string): string | null => {
  const t = new Date(`${iso.slice(0, 10)}T12:00:00Z`);
  return Number.isNaN(t.getTime()) ? null : t.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
};

// shortcut: the data has the local race date but no start time, so "finished" waits until 12:00 UTC the
// next day, after every F1 race has ended (night races start up to ~06:00 UTC the next day). Export the
// F1DB race start time to switch the moment the race ends.
const FINISHED_AFTER_MS = 36 * 3600e3;

/** Headline status: an upcoming race is a live forecast; once the race is surely over it is the final one. */
export function raceStatus(latest: Latest, now: Date): { label: string; detail: string } {
  const when = latest.session ? SESSION[latest.session] ?? latest.session : "";
  const madeOn = day(latest.forecastAt ?? latest.generatedAt);
  const made = madeOn ? `Forecast made ${madeOn}${when ? `, ${when}` : ""}.` : when ? `Forecast made ${when}.` : "";
  const raceDay = latest.raceDate?.slice(0, 10) ?? "";
  const raceOn = raceDay ? day(raceDay) : null;
  if (!raceOn) return { label: "Race forecast", detail: made }; // missing or malformed race date
  const sinceRaceDay = now.getTime() - Date.parse(`${raceDay}T00:00:00Z`);
  if (sinceRaceDay >= FINISHED_AFTER_MS) return { label: "Final forecast · race finished", detail: `Raced on ${raceOn}. This was the last forecast before the start; the next race's forecast replaces it.` };
  return { label: sinceRaceDay >= 0 ? "Race forecast · race day" : "Race forecast", detail: `Race on ${raceOn}. ${made}`.trim() };
}
