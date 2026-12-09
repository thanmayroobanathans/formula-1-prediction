# PITWALL · Nightfall Edition (website)

Static, zero-cost site: Vite + TypeScript + Three.js + GSAP. No backend, no paid APIs.
Predictions are plain JSON files written by the engine's GitHub Actions workflow.

```bash
cd site
npm install
npm run dev        # http://localhost:5173
npm test           # simulator + schema unit tests
npm run build      # -> site/dist (static, relative paths, works under /<repo>/)
```

## Deploy (GitHub Pages)

`.github/workflows/pages.yml` builds `site/` and deploys on every push to `main` that touches `site/`,
and again after the `update-site-data` workflow refreshes the JSON.

One-time setup: **Settings > Pages > Build and deployment > Source: GitHub Actions.**
GitHub Pages on a *private* repo needs a paid GitHub plan; on a free plan the repo must be public.

## Data

| File | Written by | Used by |
| --- | --- | --- |
| `public/data/predictions/latest.json` | `python -m pitwall.predict.site_export` (step in `update-site-data`) | The Furnace |
| `public/data/dossiers/<raceId>.json` | same | Race Dossier |
| `public/data/dossiers/monaco-1984.json` | hand-written demo | Race Dossier demo tab |

`latest.json`:

```json
{ "raceId": "2026-23", "raceName": "Abu Dhabi Grand Prix", "generatedAt": "...", "sims": 12000,
  "drivers": [{ "code": "VER", "name": "Max Verstappen", "team": "Red Bull", "winProb": 0.407,
                "podiumProb": 0.774, "bookmakerOdds": 3.1, "modelOdds": 2.45, "edge": 0.041 }],
  "pdfUrl": "https://..." }
```

`bookmakerOdds`, `modelOdds`, `edge`, `strategy`, `safetyCarProb` and `pdfUrl` are optional. The
licence-clean engine has no bookmaker feed, so the edge column stays empty until odds are added.
Files are validated with zod (`src/schema.ts`); a missing or malformed file shows an empty state.

## The garage (3D cars and the place)

- `src/carkit.ts` builds three original cars from code: **1984 Turbo**, **1998 V10** and **2026 Ground Effect**
  (halo, covered wheels). Bodywork is lofted from smooth cross-sections; wings are real airfoil profiles;
  tyres are lathe-turned; liveries are original designs painted on a canvas texture. No real liveries,
  logos or helmet designs. The switcher in the hero drives the old car out and rolls the next one in,
  and the engine synth changes voice (turbo four, V10, V6 turbo-hybrid).
- `src/env.ts` builds the place: wet asphalt with puddles over a mirror, red-white kerbs, street lamps,
  harbour yachts, plus the skyline, armco, searchlights and rain in `src/scene.ts`.
- Built to the cinema-skill house rules: lit backdrop and haze instead of black, key/rim/fill plus practical
  lights in frame, thin bright edges instead of flat glow, the camera always drifting slowly.
- Scrolling is smoothed with Lenis (off when the visitor prefers reduced motion).

## Drop in the 3D car (`car.glb`)

1. Put your licensed model at `site/public/models/car.glb` (nose along +x; it is auto-scaled to about 4.6 m)
   and set `"carGlb": true` in `site/public/assets.json`. It replaces the procedural 1984 car.
2. Compress it with Draco, for example `npx gltf-transform optimize in.glb public/models/car.glb --compress draco`
   (add `--texture-compress ktx2` for KTX2 textures; the loader needs the KTX2 transcoder if you use them).
3. The loader hides meshes and strips textures whose names contain logo, decal, sticker, sponsor, livery,
   brand, badge or text. Still check the model by eye: team liveries and helmet designs are trademarks.

Until `car.glb` exists the site uses a primitive-built 1984 car (no halo, exposed helmet, flat floor, tall rear wing).
The Draco decoder is copied into `public/draco/` automatically on `npm run dev/build`.

## Engine audio (per era)

Audio stays silent until **Ignite engine** is pressed; the mute button is remembered in `localStorage`.
Each car has its own voice and Engine Spec card 02 follows the selected car:

| Car | Sound |
|---|---|
| 1984 | 1.5 L turbo four: Web Audio synth with wastegate chatter and turbo whistle. A Commons recording of the Toleman-Hart TG183B (Edvvc, CC BY-SA 3.0) is the intended source but could not be downloaded (rate-limited); add it as `public/audio/engine-1984.ogg` and an `engine1984` key in `public/assets.json` |
| 1998 | 3.0 L V10: recording of the Williams-Renault FW18 (1996, V10) by Edvvc, CC BY-SA 3.0, Wikimedia Commons |
| 2026 | 1.6 L V6 turbo-hybrid: Web Audio synth (no openly licensed V6 hybrid recording exists on Commons) with MGU-K whine |

Recordings are 2.5 s clips of the loudest passage, mono, loudness-normalised, Vorbis
(`public/audio/engine-<era>.ogg`), listed in `public/assets.json` and played granularly with the
grain rate following the rev curve. When a file is missing or the browser cannot decode Ogg Vorbis,
the synth plays instead. The sound pans as the camera orbits. Credits are in
`licences/registry.json`.

## Performance and accessibility

- Renderer: three.js `WebGPURenderer`, which uses WebGPU where available and falls back to
  WebGL2 automatically (`#stage[data-backend]` says which). Post-processing is a TSL chain:
  lens raindrops + motion blur (camera moves), depth of field, bloom, chromatic aberration (fast
  scroll only), film grain and a vignette. Phones run a lighter chain (no DOF or aberration, 4 blur
  taps, pixel ratio 1.5). The wet road is a planar reflector rather than screen-space
  reflections: exact for a flat road and cheaper.
- The 3D scene is a lazy chunk loaded after first paint; the first bundle has no three.js.
- Adaptive quality: under 50 fps for 3 s drops the post chain; low power mode (rain, reflections
  and beams off, static render) only after 3 s under 30 fps, or for `prefers-reduced-motion`
  (which also turns off the scroll camera choreography, post FX and pointer effects).
- Testing helpers: `?fx=high` skips the FPS watchdog, `?fx=low` forces low power,
  `?gpu=webgl` forces the WebGL2 backend.
- Textures are 512 px JPEG and the HDRI 512x256 RGBE; KTX2/Basis compression was not used
  because the `toktx` encoder is not available in the build environment.
- Keyboard navigable, skip link, labelled icon buttons, text description on the 3D canvas, 44 px touch targets.
