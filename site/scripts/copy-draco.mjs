// Copies three's Draco decoder next to the site so the GLB loader works without a CDN.
import { cpSync, mkdirSync, existsSync } from "node:fs";
const src = new URL("../node_modules/three/examples/jsm/libs/draco/gltf/", import.meta.url);
const dst = new URL("../public/draco/", import.meta.url);
if (!existsSync(src)) { console.warn("draco decoder not found; run npm install first"); process.exit(0); }
mkdirSync(dst, { recursive: true });
cpSync(src, dst, { recursive: true });
