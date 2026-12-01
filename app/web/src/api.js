// Data access for the open-source fan preview. Static example files only: no accounts, no
// payments, no backend. "Pass" is a local preview toggle so the full fan UX can be explored.
// Gated (paid-tier) JSON is requested ONLY when the preview pass is on; the default view
// never downloads it.
import { CONFIG } from "../config.js";

const j = async url => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  return r.json();
};

let preview = false;
export const previewOn = () => preview;
export function setPreview(on) { preview = on; }

export const loadIndex = () => j(`${CONFIG.dataBase}/index.json`);
export const loadFree = (gp, stage) => j(`${CONFIG.dataBase}/${gp}/${stage}.free.json`);
/** Full 20-driver payload, or null unless the preview pass is on. */
export const loadFull = (gp, stage) => (preview ? j(`${CONFIG.dataBase}/${gp}/${stage}.paid.json`) : Promise.resolve(null));
export const loadScorecards = async () => (await j(`${CONFIG.dataBase}/scorecards.json`)).scorecards;
