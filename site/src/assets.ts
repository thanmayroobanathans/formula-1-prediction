/** Optional files (car.glb, per-era engine recordings) are only requested when
 *  public/assets.json lists them, so a missing file never shows up as a 404 in the console.
 *  A value of true means "present at the default path"; a string is the file's path. */
let manifest: Promise<Record<string, boolean | string>> | null = null;

export function optionalAsset(key: string): Promise<boolean | string> {
  manifest ??= fetch(`${import.meta.env.BASE_URL}assets.json`)
    .then((r) => (r.ok ? r.json() : {}))
    .catch(() => ({}));
  return manifest.then((m) => m[key] ?? false);
}
