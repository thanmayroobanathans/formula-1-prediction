import { z } from "zod";

const prob = z.number().min(0).max(1);

/** True only for absolute http(s) URLs. A javascript: or data: URL in an href would run when clicked. */
export const isWebUrl = (s: string): boolean => {
  try { const u = new URL(s); return u.protocol === "https:" || u.protocol === "http:"; } catch { return false; }
};
// A bad link or date is dropped (undefined) instead of failing the whole file, so the forecast still shows.
const webUrl = z.string().refine(isWebUrl).optional().catch(undefined);
const isoDay = z.string().regex(/^\d{4}-\d{2}-\d{2}/).refine((s) => !Number.isNaN(Date.parse(`${s.slice(0, 10)}T00:00:00Z`))).optional().catch(undefined);

export const DriverSchema = z.object({
  code: z.string().min(2).max(4),
  name: z.string(),
  team: z.string().optional(),
  winProb: prob,
  podiumProb: prob.optional(),
  bookmakerOdds: z.number().positive().optional(), // decimal odds
  modelOdds: z.number().positive().optional(), // decimal odds
  edge: z.number().optional(), // modelProb - impliedProb
});

export const LatestSchema = z.object({
  raceId: z.string(),
  raceName: z.string(),
  raceDate: isoDay, // YYYY-MM-DD
  session: z.string().optional(), // pre / practice / quali
  forecastAt: z.string().optional(), // when the forecast was made (generatedAt is the export time)
  generatedAt: z.string(),
  sims: z.number().int().positive().optional(),
  modelLabel: z.string().optional(),
  drivers: z.array(DriverSchema).min(1),
  strategy: z.string().optional(),
  safetyCarProb: prob.optional(),
  pdfUrl: webUrl,
});

export const DossierSchema = z.object({
  raceId: z.string(),
  title: z.string(),
  demo: z.boolean().optional(),
  car: z.string(),
  weather: z.string(),
  gridToFinish: z.string(),
  safetyCar: z.string(),
  strategy: z.string().optional(),
  notes: z.string().optional(),
  pdfUrl: webUrl,
});

export type Driver = z.infer<typeof DriverSchema>;
export type Latest = z.infer<typeof LatestSchema>;
export type Dossier = z.infer<typeof DossierSchema>;
