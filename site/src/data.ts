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

/** Heat colour for a win probability (steel-blue -> gold -> amber -> ember). */
export function heat(p: number): string {
  if (p < 0.1) return "#5B7A99";
  if (p < 0.15) return "#C9A464";
  if (p < 0.25) return "#F5A524";
  return "#FF5A1F";
}
