// Data access: plain static JSON files under CONFIG.dataBase (written by the export step).
// No accounts, no payments, no backend: every forecast is public.
import { CONFIG } from "../config.js";

const j = async url => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  return r.json();
};
const maybe = async url => { try { return await j(url); } catch { return null; } };

export const loadIndex = () => j(`${CONFIG.dataBase}/index.json`);
export const loadFree = (gp, stage) => j(`${CONFIG.dataBase}/${gp}/${stage}.free.json`);
/** The full 20-driver payload for a session, or null if it was not published. */
export const loadFull = (gp, stage) => maybe(`${CONFIG.dataBase}/${gp}/${stage}.paid.json`);
export async function loadScorecards() {
  return (await maybe(`${CONFIG.dataBase}/scorecards.json`))?.scorecards ?? [];
}
