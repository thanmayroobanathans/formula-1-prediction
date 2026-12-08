/** Optional files (car.glb, engine.ogg) are only requested when public/assets.json says they exist,
 *  so a missing file never shows up as a 404 in the console. */
let manifest: Promise<Record<string, boolean>> | null = null;

export function optionalAsset(key: "carGlb" | "engineOgg"): Promise<boolean> {
  manifest ??= fetch(`${import.meta.env.BASE_URL}assets.json`)
    .then((r) => (r.ok ? r.json() : {}))
    .catch(() => ({}));
  return manifest.then((m) => m[key] === true);
}
