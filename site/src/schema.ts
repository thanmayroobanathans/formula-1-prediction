import { z } from "zod";

const prob = z.number().min(0).max(1);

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
  raceDate: z.string().optional(), // YYYY-MM-DD
  session: z.string().optional(), // pre / practice / quali
  forecastAt: z.string().optional(), // when the forecast was made (generatedAt is the export time)
  generatedAt: z.string(),
  sims: z.number().int().positive().optional(),
  modelLabel: z.string().optional(),
  drivers: z.array(DriverSchema).min(1),
  strategy: z.string().optional(),
  safetyCarProb: prob.optional(),
  pdfUrl: z.string().optional(),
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
  pdfUrl: z.string().optional(),
});

export type Driver = z.infer<typeof DriverSchema>;
export type Latest = z.infer<typeof LatestSchema>;
export type Dossier = z.infer<typeof DossierSchema>;
