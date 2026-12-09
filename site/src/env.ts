import * as THREE from "three";
import { glowPoints } from "./glowpoints";

/** The "place": wet Monaco street at night. Practical lights in frame justify the lighting (cinema-skill rule). */

function glowTexture(): THREE.CanvasTexture {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d")!;
  const r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, "rgba(255,236,200,1)"); r.addColorStop(0.18, "rgba(255,190,110,0.55)"); r.addColorStop(1, "rgba(255,160,60,0)");
  g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}

/** Alpha map for the asphalt layer above the mirror: mostly asphalt, with puddles that let the reflection through. */
/** Poly Haven "Asphalt Track" (CC0, Dimitrios Savva), 512 px, loaded lazily into the floor. */
export function asphaltMaps(): { map: THREE.Texture; normalMap: THREE.Texture; roughnessMap: THREE.Texture } {
  const base = `${import.meta.env.BASE_URL}textures/asphalt_track_`;
  const load = (name: string, srgb = false): THREE.Texture => {
    const t = new THREE.TextureLoader().load(`${base}${name}_512.jpg`);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(60, 60); t.anisotropy = 4;
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };
  return { map: load("diff", true), normalMap: load("nor_gl"), roughnessMap: load("rough") };
}

/** Dark asphalt over the mirror; puddles (alpha holes) let the reflection through. */
export function wetAsphalt(): THREE.MeshStandardMaterial {
  const S = 512;
  const c = document.createElement("canvas"); c.width = c.height = S;
  const g = c.getContext("2d")!;
  g.fillStyle = "rgb(150,150,150)"; g.fillRect(0, 0, S, S);
  for (let i = 0; i < 3500; i++) { const v = 120 + Math.random() * 70; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(Math.random() * S, Math.random() * S, 2, 2); }
  for (let i = 0; i < 22; i++) {
    const x = Math.random() * S, y = Math.random() * S, r = 20 + Math.random() * 70;
    for (const [dx, dy] of [[0, 0], [S, 0], [-S, 0], [0, S], [0, -S]]) {
      const rg = g.createRadialGradient(x + dx, y + dy, 0, x + dx, y + dy, r);
      rg.addColorStop(0, "rgba(25,25,25,1)"); rg.addColorStop(0.65, "rgba(40,40,40,0.9)"); rg.addColorStop(1, "rgba(150,150,150,0)");
      g.fillStyle = rg; g.save(); g.translate(x + dx, y + dy); g.scale(1.8, 0.7); g.translate(-(x + dx), -(y + dy));
      g.beginPath(); g.arc(x + dx, y + dy, r, 0, Math.PI * 2); g.fill(); g.restore();
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(20, 20);
  return new THREE.MeshStandardMaterial({ color: 0x2a2d33, roughness: 0.85, metalness: 0, alphaMap: tex, transparent: true, depthWrite: false, ...asphaltMaps() });
}

export function makeKerbs(): THREE.InstancedMesh {
  const n = 70;
  const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(0.98, 0.035, 0.42), new THREE.MeshStandardMaterial({ roughness: 0.45, metalness: 0.1 }), n);
  const m = new THREE.Matrix4(), red = new THREE.Color(0x6e1812), white = new THREE.Color(0x8f8b84);
  for (let i = 0; i < n; i++) { m.setPosition(-35 + i, 0.017, -3.55); mesh.setMatrixAt(i, m); mesh.setColorAt(i, i % 2 ? red : white); }
  return mesh;
}

export function makeLamps(): THREE.Group {
  const g = new THREE.Group();
  const pole = new THREE.MeshStandardMaterial({ color: 0x1b1e24, metalness: 0.7, roughness: 0.4 });
  const head = new THREE.MeshStandardMaterial({ color: 0x2a1c04, emissive: 0xffc27a, emissiveIntensity: 2.2 });
  const sprite = new THREE.SpriteMaterial({ map: glowTexture(), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true });
  for (const x of [-15, -6, 3, 12]) {
    const p = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 5.2, 10), pole); p.position.set(x, 2.6, -4.9); g.add(p);
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, 1.0), pole); arm.position.set(x, 5.15, -4.45); g.add(arm);
    const h = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.07, 0.18), head); h.position.set(x, 5.08, -3.98); g.add(h);
    const s = new THREE.Sprite(sprite); s.scale.set(2.6, 2.6, 1); s.position.set(x, 5.0, -3.98); g.add(s);
  }
  return g;
}

export function makeYachts(): THREE.Group {
  const g = new THREE.Group();
  const hull = new THREE.MeshStandardMaterial({ color: 0x1a1d23, roughness: 0.4, metalness: 0.3 });
  const cabin = new THREE.MeshStandardMaterial({ color: 0x101216, roughness: 0.4, emissive: 0xffc27a, emissiveIntensity: 0.08 });
  const mast = new THREE.MeshStandardMaterial({ color: 0x3a3f48 });
  const lights: number[] = [];
  for (let i = 0; i < 8; i++) {
    const L = 6 + Math.random() * 8, x = -40 + i * 11 + Math.random() * 4, z = -20 - Math.random() * 6;
    const h = new THREE.Mesh(new THREE.BoxGeometry(L, 0.8, 1.8), hull); h.position.set(x, 0.4, z); g.add(h);
    const c = new THREE.Mesh(new THREE.BoxGeometry(L * 0.45, 0.6, 1.3), cabin); c.position.set(x - L * 0.1, 1.1, z); g.add(c);
    if (Math.random() < 0.6) { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 6 + Math.random() * 5, 6), mast); m.position.set(x, 4, z); g.add(m); }
    for (let k = 0; k < 6; k++) lights.push(x - L / 2 + Math.random() * L, 0.95 + Math.random() * 0.3, z + 0.92);
  }
  g.add(glowPoints(lights, null, 0.25, 0xffd9a0));
  return g;
}
