import * as THREE from "three";

/**
 * Procedural, original race cars (no real liveries, logos, sponsors or helmet designs).
 * Bodywork is lofted from superellipse cross-sections so it reads as smooth, sculpted
 * hard-surface (cinema-skill rule: build props, never people; the driver is only a plain helmet).
 * Nose points along +x, ground is y = 0, units are metres.
 */

export type CarId = "1984" | "1998" | "2026";

export interface CarInfo {
  id: CarId;
  name: string;
  engine: string;
  signature: string;
  cylinders: number; // drives the engine synth (firing frequency)
  redline: number;
}

export const CARS: CarInfo[] = [
  { id: "1984", name: "1984 Turbo", engine: "1.5 L turbo four", signature: "Flat floor · tall rear wing · no halo", cylinders: 4, redline: 11000 },
  { id: "1998", name: "1998 V10", engine: "3.0 L V10", signature: "Raised nose · grooved tyres · narrow track", cylinders: 10, redline: 17000 },
  { id: "2026", name: "2026 Ground Effect", engine: "1.6 L V6 turbo-hybrid", signature: "Halo · venturi floor · active aero", cylinders: 6, redline: 13000 },
];

export interface CarRig {
  group: THREE.Group;
  wheels: { obj: THREE.Object3D; r: number }[];
  glows: THREE.MeshStandardMaterial[]; // exhaust + brake discs, pulse with revs
  info: CarInfo;
}

/* ------------------------------------------------------------------ geometry helpers */

interface Sec { x: number; w: number; top: number; bot: number; n?: number; zc?: number }

/** Catmull-Rom through the given section values (uniform parameter) for smooth surfaces. */
function densify(secs: Sec[], steps: number): Sec[] {
  const out: Sec[] = [];
  const get = (i: number): Sec => secs[Math.max(0, Math.min(secs.length - 1, i))];
  const cr = (a: number, b: number, c: number, d: number, t: number): number =>
    0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t * t * t);
  const keys: (keyof Sec)[] = ["x", "w", "top", "bot", "n", "zc"];
  for (let i = 0; i < secs.length - 1; i++) {
    for (let s = 0; s < steps; s++) {
      const t = s / steps;
      const o = {} as Record<string, number>;
      for (const k of keys) {
        const v = (j: number): number => (get(j)[k] as number | undefined) ?? (k === "n" ? 3 : 0);
        o[k] = cr(v(i - 1), v(i), v(i + 1), v(i + 2), t);
      }
      out.push(o as unknown as Sec);
    }
  }
  out.push({ n: 3, zc: 0, ...secs[secs.length - 1] });
  return out;
}

/** Loft a closed tube through superellipse sections; uv.x runs tail->nose, uv.y around (0 = bottom). */
export function loft(secs: Sec[], radial = 32, steps = 6): THREE.BufferGeometry {
  const S = densify(secs, steps);
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const x0 = S[0].x, x1 = S[S.length - 1].x;
  for (let i = 0; i < S.length; i++) {
    const s = S[i];
    const p = 2 / (s.n ?? 3), cy = (s.top + s.bot) / 2, b = (s.top - s.bot) / 2, zc = s.zc ?? 0;
    for (let j = 0; j <= radial; j++) {
      const th = -Math.PI / 2 + (j / radial) * Math.PI * 2; // seam on the underside
      const c = Math.cos(th), sn = Math.sin(th);
      pos.push(s.x, cy + b * Math.sign(sn) * Math.abs(sn) ** p, zc + Math.max(0.001, s.w) * Math.sign(c) * Math.abs(c) ** p);
      uv.push((s.x - x0) / (x1 - x0 || 1), j / radial);
    }
  }
  const row = radial + 1;
  for (let i = 0; i < S.length - 1; i++) for (let j = 0; j < radial; j++) {
    const a = i * row + j, b2 = a + row;
    idx.push(a, b2, a + 1, a + 1, b2, b2 + 1);
  }
  // end caps
  for (const [i, flip] of [[0, true], [S.length - 1, false]] as const) {
    const s = S[i];
    const c = pos.length / 3;
    pos.push(s.x, (s.top + s.bot) / 2, s.zc ?? 0); uv.push(i ? 1 : 0, 0.5);
    for (let j = 0; j < radial; j++) {
      const a = i * row + j;
      if (flip) idx.push(c, a + 1, a); else idx.push(c, a, a + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** Inverted (downforce) cambered airfoil, chord along -x from the leading edge at x = 0, extruded across z. */
function wingGeo(chord: number, span: number, thick = 0.1, camber = 0.07): THREE.BufferGeometry {
  const N = 18, up: THREE.Vector2[] = [], lo: THREE.Vector2[] = [];
  for (let i = 0; i <= N; i++) {
    const xc = (1 - Math.cos((Math.PI * i) / N)) / 2;
    const yt = 5 * thick * (0.2969 * Math.sqrt(xc) - 0.126 * xc - 0.3516 * xc ** 2 + 0.2843 * xc ** 3 - 0.1036 * xc ** 4);
    const yc = -camber * 4 * xc * (1 - xc); // camber downward: inverted wing
    up.push(new THREE.Vector2(-xc * chord, (yc + yt) * chord));
    lo.push(new THREE.Vector2(-xc * chord, (yc - yt) * chord));
  }
  const shape = new THREE.Shape([...up, ...lo.reverse()]);
  const g = new THREE.ExtrudeGeometry(shape, { depth: span, bevelEnabled: false, curveSegments: 4 });
  g.translate(0, 0, -span / 2);
  g.computeVertexNormals();
  return g;
}

function roundedPlate(w: number, h: number, r: number, depth: number): THREE.BufferGeometry {
  const s = new THREE.Shape();
  s.moveTo(-w / 2 + r, -h / 2); s.lineTo(w / 2 - r, -h / 2); s.quadraticCurveTo(w / 2, -h / 2, w / 2, -h / 2 + r);
  s.lineTo(w / 2, h / 2 - r); s.quadraticCurveTo(w / 2, h / 2, w / 2 - r, h / 2); s.lineTo(-w / 2 + r, h / 2);
  s.quadraticCurveTo(-w / 2, h / 2, -w / 2, h / 2 - r); s.lineTo(-w / 2, -h / 2 + r); s.quadraticCurveTo(-w / 2, -h / 2, -w / 2 + r, -h / 2);
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelSize: 0.008, bevelThickness: 0.006, bevelSegments: 2 });
  g.translate(0, 0, -depth / 2);
  return g;
}

function tube(a: THREE.Vector3, b: THREE.Vector3, r: number, mat: THREE.Material): THREE.Mesh {
  const d = new THREE.Vector3().subVectors(b, a);
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, d.length(), 8), mat);
  m.position.copy(a).addScaledVector(d, 0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
  return m;
}

/* ------------------------------------------------------------------ livery (original designs) */

interface Livery { base: string; band: string; pin: string; number: string; numberInk: string; matte?: boolean }

function liveryTexture(l: Livery): THREE.CanvasTexture {
  const W = 2048, H = 512;
  const c = document.createElement("canvas"); c.width = W; c.height = H;
  const g = c.getContext("2d")!;
  // canvas y = 0 is uv.y = 1 (top of the texture); uv.y: 0 bottom, .25 +z side, .5 top, .75 -z side
  const vy = (v: number): number => (1 - v) * H;
  g.fillStyle = l.base; g.fillRect(0, 0, W, H);
  // side bands sweeping up toward the nose, on both flanks
  for (const side of [0.25, 0.75]) {
    g.fillStyle = l.band;
    g.beginPath();
    g.moveTo(W * 0.08, vy(side - 0.03)); g.lineTo(W * 0.78, vy(side - 0.07));
    g.lineTo(W * 1.0, vy(side - 0.02)); g.lineTo(W * 1.0, vy(side + 0.02));
    g.lineTo(W * 0.78, vy(side + 0.0)); g.lineTo(W * 0.08, vy(side + 0.03)); g.closePath(); g.fill();
    g.fillStyle = l.pin; g.fillRect(W * 0.05, vy(side + 0.055), W * 0.95, H * 0.006);
  }
  // spine pinstripe along the top
  g.fillStyle = l.pin; g.fillRect(W * 0.3, vy(0.505), W * 0.7, H * 0.008);
  // racing number roundel on both flanks (the -z flank is drawn rotated so it reads correctly)
  for (const [side, rot] of [[0.22, 0], [0.78, Math.PI]] as const) {
    g.save(); g.translate(W * 0.47, vy(side)); g.rotate(rot); g.scale(0.55, 1);
    g.fillStyle = l.numberInk === "#000" ? "#f2efe8" : "#0b0c10";
    g.beginPath(); g.arc(0, 0, 46, 0, Math.PI * 2); g.fill();
    g.fillStyle = l.numberInk; g.font = "bold 62px 'Bebas Neue', Impact, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
    g.fillText(l.number, 0, 4); g.restore();
  }
  // faint panel lines so the paint does not read as a perfect CG surface
  g.strokeStyle = "rgba(0,0,0,0.25)"; g.lineWidth = 2;
  for (const u of [0.33, 0.62, 0.86]) { g.beginPath(); g.moveTo(W * u, 0); g.lineTo(W * u, H); g.stroke(); }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

/* ------------------------------------------------------------------ wheels */

function wheel(R: number, W: number, rimRatio: number, mats: Mats, grooves: boolean, cover: boolean): { obj: THREE.Group; brake: THREE.MeshStandardMaterial } {
  const g = new THREE.Group();
  const ri = R * rimRatio, sw = Math.min(0.05, W * 0.18);
  // tyre profile revolved around the axle: rounded shoulders, slightly bulged sidewall
  // tyre cross-section (radius, axial position): sidewall, rounded shoulder, tread, shoulder, sidewall
  const prof: THREE.Vector2[] = [new THREE.Vector2(ri, -W / 2 + 0.012)];
  const steps = 8;
  for (let i = 0; i <= steps; i++) { const a = -Math.PI / 2 + (i / steps) * (Math.PI / 2); prof.push(new THREE.Vector2(R - sw + sw * Math.cos(a), -W / 2 + sw + sw * Math.sin(a))); }
  for (let i = 0; i <= steps; i++) { const a = (i / steps) * (Math.PI / 2); prof.push(new THREE.Vector2(R - sw + sw * Math.cos(a), W / 2 - sw + sw * Math.sin(a))); }
  prof.push(new THREE.Vector2(ri, W / 2 - 0.012));
  const tyreGeo = new THREE.LatheGeometry(prof, 48);
  tyreGeo.rotateX(Math.PI / 2);
  g.add(new THREE.Mesh(tyreGeo, grooves ? mats.grooved : mats.rubber));
  // rim barrel + face
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(ri, ri, W * 0.86, 40, 1, true), mats.rim);
  barrel.rotation.x = Math.PI / 2; g.add(barrel);
  const brakeMat = new THREE.MeshStandardMaterial({ color: 0x1a0a04, emissive: 0xff5a1f, emissiveIntensity: 0.05, roughness: 0.5, metalness: 0.4 });
  brakeMat.userData.base = 0.05;
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(ri * 0.82, ri * 0.82, 0.03, 32), brakeMat);
  disc.rotation.x = Math.PI / 2; g.add(disc);
  for (const side of [-1, 1]) {
    const face = new THREE.Group(); face.position.z = side * W * 0.4;
    if (cover) {
      const cv = new THREE.Mesh(new THREE.CircleGeometry(ri * 0.98, 40), mats.cover);
      cv.rotation.y = side < 0 ? Math.PI : 0; face.add(cv);
    } else {
      for (let k = 0; k < 6; k++) {
        const sp = new THREE.Mesh(new THREE.BoxGeometry(ri * 0.95, 0.022, 0.018), mats.rim);
        sp.position.x = Math.cos((k / 6) * Math.PI * 2) * ri * 0.47; sp.position.y = Math.sin((k / 6) * Math.PI * 2) * ri * 0.47;
        sp.rotation.z = (k / 6) * Math.PI * 2; face.add(sp);
      }
    }
    const nut = new THREE.Mesh(new THREE.CylinderGeometry(ri * 0.16, ri * 0.16, 0.04, 6), mats.nut);
    nut.rotation.x = Math.PI / 2; face.add(nut);
    // ember signature ring on the sidewall (house style, not a tyre brand)
    const ring = new THREE.Mesh(new THREE.TorusGeometry(R * 0.82, 0.007, 6, 64), mats.ember);
    ring.position.z = side * (W / 2 - 0.004); face.position.z = side * W * 0.4; ring.position.z -= face.position.z;
    face.add(ring);
    g.add(face);
  }
  return { obj: g, brake: brakeMat };
}

/* ------------------------------------------------------------------ materials */

interface Mats {
  paint: THREE.MeshPhysicalMaterial; carbon: THREE.MeshStandardMaterial; dark: THREE.MeshStandardMaterial;
  rubber: THREE.MeshStandardMaterial; grooved: THREE.MeshStandardMaterial; rim: THREE.MeshStandardMaterial;
  cover: THREE.MeshStandardMaterial; nut: THREE.MeshStandardMaterial; ember: THREE.MeshStandardMaterial;
  helmet: THREE.MeshPhysicalMaterial; visor: THREE.MeshPhysicalMaterial; wingPaint: THREE.MeshPhysicalMaterial;
  wingCarbon: THREE.MeshPhysicalMaterial; rimLight: THREE.MeshStandardMaterial;
}

function groovedTexture(): THREE.CanvasTexture {
  const c = document.createElement("canvas"); c.width = 16; c.height = 256;
  const g = c.getContext("2d")!; g.fillStyle = "#0b0c0e"; g.fillRect(0, 0, 16, 256);
  g.fillStyle = "#000"; for (const y of [40, 100, 156, 216]) g.fillRect(0, y, 16, 10);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}

/** Dark 2x2 twill weave used as a bump map so the rear wing reads as carbon fibre. */
let weave: THREE.CanvasTexture | null = null;
function carbonWeave(): THREE.CanvasTexture {
  if (weave) return weave;
  const c = document.createElement("canvas"); c.width = c.height = 64;
  const g = c.getContext("2d")!;
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    const on = (x + y) % 4 < 2;
    const grad = g.createLinearGradient(x * 8, y * 8, x * 8 + (on ? 8 : 0), y * 8 + (on ? 0 : 8));
    grad.addColorStop(0, "#202020"); grad.addColorStop(0.5, "#9a9a9a"); grad.addColorStop(1, "#202020");
    g.fillStyle = grad; g.fillRect(x * 8, y * 8, 8, 8);
  }
  weave = new THREE.CanvasTexture(c); weave.wrapS = weave.wrapT = THREE.RepeatWrapping; weave.repeat.set(6, 6);
  return weave;
}

function materials(l: Livery): Mats {
  const tex = liveryTexture(l);
  return {
    paint: new THREE.MeshPhysicalMaterial({ map: tex, roughness: l.matte ? 0.55 : 0.32, metalness: l.matte ? 0.1 : 0.25, clearcoat: l.matte ? 0.1 : 1, clearcoatRoughness: 0.12 }),
    wingPaint: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(l.base).multiplyScalar(0.85), roughness: 0.4, metalness: 0.2, clearcoat: 0.6 }),
    carbon: new THREE.MeshStandardMaterial({ color: 0x15171b, roughness: 0.45, metalness: 0.35 }),
    // rear wing: dark clearcoated carbon (#14171C) so it reads as carbon, never a painted slab
    wingCarbon: new THREE.MeshPhysicalMaterial({ color: 0x14171c, roughness: 0.75, metalness: 0, bumpMap: carbonWeave(), bumpScale: 0.6, clearcoat: 0.6, clearcoatRoughness: 0.04, envMapIntensity: 0.2, specularIntensity: 0.25 }),
    rimLight: new THREE.MeshStandardMaterial({ color: 0x2a1a04, emissive: 0xf5a524, emissiveIntensity: 2.2, roughness: 0.4 }),
    dark: new THREE.MeshStandardMaterial({ color: 0x08090b, roughness: 0.7, metalness: 0.2 }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x0c0d0f, roughness: 0.88 }),
    grooved: new THREE.MeshStandardMaterial({ map: groovedTexture(), roughness: 0.9 }),
    rim: new THREE.MeshStandardMaterial({ color: 0x8a8f98, roughness: 0.28, metalness: 0.95 }),
    cover: new THREE.MeshStandardMaterial({ color: 0x1d2026, roughness: 0.35, metalness: 0.7 }),
    nut: new THREE.MeshStandardMaterial({ color: 0x2a1a04, emissive: 0xf5a524, emissiveIntensity: 0.6, metalness: 0.6, roughness: 0.3 }),
    ember: new THREE.MeshStandardMaterial({ color: 0x2a0d03, emissive: 0xff5a1f, emissiveIntensity: 1.6 }),
    helmet: new THREE.MeshPhysicalMaterial({ color: 0xdedbd4, roughness: 0.25, clearcoat: 1 }),
    visor: new THREE.MeshPhysicalMaterial({ color: 0x0a0c10, roughness: 0.05, metalness: 0.9, clearcoat: 1 }),
  };
}

/* ------------------------------------------------------------------ the three cars */

interface Spec {
  livery: Livery;
  mono: Sec[];
  pods: Sec[];
  axleF: number; axleR: number;
  front: { R: number; W: number; z: number };
  rear: { R: number; W: number; z: number };
  rimRatio: number; grooves?: boolean; covers?: boolean;
  floor: { x0: number; x1: number; half: number; y: number };
  fw: { x: number; y: number; span: number; chords: number[]; aoa: number[]; plate: [number, number] };
  rw: { x: number; y: number; span: number; chords: number[]; aoa: number[]; plate: [number, number] };
  helmet: { x: number; y: number };
  cockpit: { x: number; y: number; len: number; wid: number };
  airbox?: { x: number; y: number };
  halo?: boolean;
  exhaust: { x: number; y: number; z: number[] };
  hungWing?: boolean;
}

const SPECS: Record<CarId, Spec> = {
  "1984": {
    livery: { base: "#1d2128", band: "#FF5A1F", pin: "#F5A524", number: "13", numberInk: "#000" },
    mono: [
      { x: -1.95, w: 0.12, top: 0.42, bot: 0.22 }, { x: -1.6, w: 0.22, top: 0.52, bot: 0.15 },
      { x: -1.0, w: 0.3, top: 0.62, bot: 0.11 }, { x: -0.45, w: 0.34, top: 0.74, bot: 0.11, n: 3.4 },
      { x: -0.12, w: 0.34, top: 0.66, bot: 0.11 }, { x: 0.25, w: 0.32, top: 0.58, bot: 0.11 },
      { x: 0.75, w: 0.25, top: 0.54, bot: 0.12 }, { x: 1.35, w: 0.19, top: 0.45, bot: 0.14 },
      { x: 1.9, w: 0.12, top: 0.36, bot: 0.17 }, { x: 2.25, w: 0.05, top: 0.3, bot: 0.21, n: 2.4 },
    ],
    pods: [
      { x: -1.32, w: 0.05, top: 0.27, bot: 0.12, zc: 0.42 }, { x: -1.1, w: 0.14, top: 0.34, bot: 0.1, zc: 0.47 },
      { x: -0.5, w: 0.2, top: 0.42, bot: 0.09, zc: 0.52 }, { x: 0.25, w: 0.2, top: 0.44, bot: 0.09, zc: 0.53 },
      { x: 0.55, w: 0.17, top: 0.41, bot: 0.1, zc: 0.52, n: 5 },
    ],
    axleF: 1.45, axleR: -1.25,
    front: { R: 0.32, W: 0.3, z: 0.74 }, rear: { R: 0.37, W: 0.5, z: 0.7 }, rimRatio: 0.6,
    floor: { x0: -1.55, x1: 0.8, half: 0.64, y: 0.07 },
    fw: { x: 2.25, y: 0.14, span: 1.72, chords: [0.42], aoa: [0.1], plate: [0.5, 0.22] },
    rw: { x: -1.86, y: 1.0, span: 1.12, chords: [0.5, 0.3], aoa: [0.12, 0.42], plate: [0.66, 0.5] },
    helmet: { x: -0.02, y: 0.7 }, cockpit: { x: 0.05, y: 0.6, len: 0.5, wid: 0.24 },
    exhaust: { x: -1.98, y: 0.33, z: [0.13, -0.13] },
  },
  "1998": {
    livery: { base: "#e9e6df", band: "#F5A524", pin: "#1d2128", number: "7", numberInk: "#000" },
    mono: [
      { x: -2.05, w: 0.08, top: 0.42, bot: 0.24 }, { x: -1.8, w: 0.16, top: 0.5, bot: 0.17 },
      { x: -1.3, w: 0.26, top: 0.62, bot: 0.13 }, { x: -0.7, w: 0.3, top: 0.8, bot: 0.12 },
      { x: -0.32, w: 0.3, top: 0.98, bot: 0.12, n: 3.6 }, { x: -0.05, w: 0.31, top: 0.76, bot: 0.12 },
      { x: 0.35, w: 0.29, top: 0.7, bot: 0.13 }, { x: 0.9, w: 0.23, top: 0.64, bot: 0.2 },
      { x: 1.5, w: 0.16, top: 0.56, bot: 0.3 }, { x: 2.0, w: 0.1, top: 0.5, bot: 0.35 },
      { x: 2.35, w: 0.05, top: 0.45, bot: 0.38, n: 2.4 },
    ],
    pods: [
      { x: -1.35, w: 0.05, top: 0.3, bot: 0.12, zc: 0.4 }, { x: -1.1, w: 0.14, top: 0.42, bot: 0.1, zc: 0.45 },
      { x: -0.4, w: 0.19, top: 0.55, bot: 0.09, zc: 0.5 }, { x: 0.25, w: 0.18, top: 0.56, bot: 0.09, zc: 0.5 },
      { x: 0.5, w: 0.15, top: 0.53, bot: 0.11, zc: 0.49, n: 5 },
    ],
    axleF: 1.55, axleR: -1.35,
    front: { R: 0.33, W: 0.3, z: 0.7 }, rear: { R: 0.35, W: 0.38, z: 0.66 }, rimRatio: 0.6, grooves: true,
    floor: { x0: -1.6, x1: 0.75, half: 0.6, y: 0.06 },
    fw: { x: 2.4, y: 0.12, span: 1.6, chords: [0.36, 0.2], aoa: [0.08, 0.35], plate: [0.46, 0.22] },
    rw: { x: -1.98, y: 0.86, span: 1.0, chords: [0.42, 0.24], aoa: [0.14, 0.45], plate: [0.62, 0.44] },
    helmet: { x: 0.12, y: 0.78 }, cockpit: { x: 0.2, y: 0.71, len: 0.48, wid: 0.23 },
    airbox: { x: -0.22, y: 0.9 }, hungWing: true,
    exhaust: { x: -2.0, y: 0.38, z: [0.12, -0.12] },
  },
  "2026": {
    livery: { base: "#16191e", band: "#5B7A99", pin: "#FF5A1F", number: "26", numberInk: "#F5A524", matte: true },
    mono: [
      { x: -2.35, w: 0.07, top: 0.4, bot: 0.26 }, { x: -2.0, w: 0.16, top: 0.48, bot: 0.18 },
      { x: -1.3, w: 0.27, top: 0.6, bot: 0.11 }, { x: -0.65, w: 0.3, top: 0.78, bot: 0.1 },
      { x: -0.3, w: 0.28, top: 0.9, bot: 0.1, n: 3.4 }, { x: -0.02, w: 0.3, top: 0.7, bot: 0.1 },
      { x: 0.45, w: 0.28, top: 0.62, bot: 0.11 }, { x: 1.1, w: 0.2, top: 0.5, bot: 0.14 },
      { x: 1.8, w: 0.13, top: 0.4, bot: 0.17 }, { x: 2.4, w: 0.08, top: 0.32, bot: 0.19 },
      { x: 2.7, w: 0.04, top: 0.28, bot: 0.21, n: 2.4 },
    ],
    pods: [
      { x: -1.55, w: 0.05, top: 0.3, bot: 0.2, zc: 0.36 }, { x: -1.2, w: 0.13, top: 0.4, bot: 0.24, zc: 0.42 },
      { x: -0.5, w: 0.2, top: 0.56, bot: 0.28, zc: 0.5 }, { x: 0.25, w: 0.22, top: 0.6, bot: 0.3, zc: 0.53 },
      { x: 0.6, w: 0.18, top: 0.56, bot: 0.32, zc: 0.53, n: 5 },
    ],
    axleF: 1.75, axleR: -1.6,
    front: { R: 0.36, W: 0.3, z: 0.8 }, rear: { R: 0.36, W: 0.4, z: 0.78 }, rimRatio: 0.72, covers: true,
    floor: { x0: -1.95, x1: 1.0, half: 0.7, y: 0.05 },
    fw: { x: 2.75, y: 0.12, span: 1.9, chords: [0.34, 0.22, 0.16], aoa: [0.06, 0.3, 0.55], plate: [0.56, 0.28] },
    rw: { x: -2.2, y: 0.92, span: 1.0, chords: [0.44, 0.26], aoa: [0.1, 0.38], plate: [0.62, 0.42] },
    helmet: { x: 0.05, y: 0.73 }, cockpit: { x: 0.12, y: 0.66, len: 0.5, wid: 0.24 },
    airbox: { x: -0.2, y: 0.84 }, halo: true,
    exhaust: { x: -2.36, y: 0.36, z: [0] },
  },
};

export function buildCar(id: CarId): CarRig {
  const sp = SPECS[id];
  const info = CARS.find((c) => c.id === id)!;
  const m = materials(sp.livery);
  const car = new THREE.Group(); car.name = `car-${id}`;
  const add = <T extends THREE.Object3D>(o: T): T => { car.add(o); return o; };

  add(new THREE.Mesh(loft(sp.mono, 36, 7), m.paint));
  for (const s of [1, -1]) add(new THREE.Mesh(loft(sp.pods.map((p) => ({ ...p, zc: (p.zc ?? 0) * s })), 28, 6), m.paint));
  // dark intake mouths on the sidepods
  const podFront = sp.pods[sp.pods.length - 1];
  for (const s of [1, -1]) {
    const mouth = add(new THREE.Mesh(new THREE.CircleGeometry(1, 28), m.dark));
    mouth.scale.set(podFront.w * 0.8, (podFront.top - podFront.bot) * 0.36, 1);
    mouth.position.set(podFront.x + 0.012, (podFront.top + podFront.bot) / 2, (podFront.zc ?? 0) * s);
    mouth.rotation.y = Math.PI / 2;
  }

  // floor plate (top view taper) + small diffuser strakes
  const fl = new THREE.Shape();
  const { x0, x1, half } = sp.floor;
  fl.moveTo(x0, -half * 0.7); fl.lineTo(x1 - 0.25, -half); fl.quadraticCurveTo(x1, -half, x1, -half * 0.5);
  fl.lineTo(x1, half * 0.5); fl.quadraticCurveTo(x1, half, x1 - 0.25, half); fl.lineTo(x0, half * 0.7); fl.closePath();
  const floor = add(new THREE.Mesh(new THREE.ExtrudeGeometry(fl, { depth: 0.03, bevelEnabled: false }), m.carbon));
  floor.rotation.x = Math.PI / 2; floor.position.y = sp.floor.y + 0.03;
  for (const z of [-0.35, 0, 0.35]) {
    const st = add(new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.12, 0.012), m.carbon));
    st.position.set(x0 + 0.18, sp.floor.y + 0.09, z); st.rotation.z = 0.25;
  }

  // cockpit opening, helmet with visor, roll hoop
  const ck = add(new THREE.Mesh(new THREE.SphereGeometry(1, 28, 12), m.dark));
  ck.scale.set(sp.cockpit.len / 2, 0.05, sp.cockpit.wid); ck.position.set(sp.cockpit.x, sp.cockpit.y, 0);
  const helmet = add(new THREE.Mesh(new THREE.SphereGeometry(0.135, 32, 20), m.helmet));
  helmet.position.set(sp.helmet.x, sp.helmet.y, 0);
  const visor = add(new THREE.Mesh(new THREE.SphereGeometry(0.137, 32, 8, -0.9, 1.8, 1.15, 0.42), m.visor));
  visor.position.copy(helmet.position); visor.rotation.y = Math.PI / 2;
  if (sp.airbox) {
    const mouth = add(new THREE.Mesh(new THREE.CircleGeometry(1, 24), m.dark));
    mouth.scale.set(0.09, 0.075, 1); mouth.rotation.y = Math.PI / 2; mouth.position.set(sp.airbox.x + 0.02, sp.airbox.y, 0);
  } else {
    const hoop = add(new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.022, 8, 24, Math.PI), m.carbon));
    hoop.rotation.y = Math.PI / 2; hoop.position.set(sp.helmet.x - 0.28, sp.helmet.y - 0.06, 0);
  }

  // mirrors on stalks
  for (const s of [1, -1]) {
    const mx = sp.cockpit.x + 0.42, my = sp.cockpit.y + 0.06, mz = s * 0.42;
    add(tube(new THREE.Vector3(mx, my - 0.06, s * 0.24), new THREE.Vector3(mx, my, mz), 0.008, m.carbon));
    const mir = add(new THREE.Mesh(roundedPlate(0.1, 0.05, 0.02, 0.03), m.paint));
    mir.position.set(mx, my, mz); mir.rotation.y = Math.PI / 2;
  }

  // halo
  if (sp.halo) {
    const hx = sp.helmet.x;
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(hx - 0.35, 0.72, 0.3), new THREE.Vector3(hx - 0.05, 0.9, 0.33), new THREE.Vector3(hx + 0.3, 0.92, 0.25),
      new THREE.Vector3(hx + 0.45, 0.9, 0), new THREE.Vector3(hx + 0.3, 0.92, -0.25), new THREE.Vector3(hx - 0.05, 0.9, -0.33),
      new THREE.Vector3(hx - 0.35, 0.72, -0.3),
    ]);
    add(new THREE.Mesh(new THREE.TubeGeometry(curve, 64, 0.024, 10, false), m.carbon));
    add(tube(new THREE.Vector3(hx + 0.45, 0.9, 0), new THREE.Vector3(hx + 0.68, 0.62, 0), 0.026, m.carbon));
  }

  // wings: airfoil elements + rounded endplates
  const wingSet = (w: Spec["fw"], rear: boolean): void => {
    let x = w.x, y = w.y;
    w.chords.forEach((c, i) => {
      const mat = rear ? m.wingCarbon : i === 0 ? m.wingPaint : m.carbon;
      const el = add(new THREE.Mesh(wingGeo(c, w.span), mat));
      el.position.set(x, y, 0); el.rotation.z = -w.aoa[i];
      x -= c * 0.78; y += c * 0.28 * (rear ? 1 : 0.8);
    });
    for (const s of [1, -1]) {
      const px = w.x - w.plate[0] / 2 + 0.06, py = w.y + (rear ? 0.02 : w.plate[1] / 2 - 0.05);
      const pl = add(new THREE.Mesh(roundedPlate(w.plate[0], w.plate[1], 0.05, 0.016), rear ? m.wingCarbon : m.wingPaint));
      pl.position.set(px, py, s * w.span / 2);
      if (rear) {
        // amber rim-light along the top and trailing edges of each endplate (outer face)
        const z = s * (w.span / 2 + 0.019); // just outside the bevelled endplate face
        const top = add(new THREE.Mesh(new THREE.BoxGeometry(w.plate[0] - 0.06, 0.022, 0.006), m.rimLight));
        top.position.set(px, py + w.plate[1] / 2 - 0.014, z);
        const back = add(new THREE.Mesh(new THREE.BoxGeometry(0.022, w.plate[1] - 0.06, 0.006), m.rimLight));
        back.position.set(px - w.plate[0] / 2 + 0.014, py, z);
      }
    }
  };
  wingSet(sp.fw, false); wingSet(sp.rw, true);
  // front wing mounts
  const noseTip = sp.mono[sp.mono.length - 1];
  if (sp.hungWing) {
    for (const s of [1, -1]) add(tube(new THREE.Vector3(sp.fw.x - 0.25, noseTip.bot - 0.05, s * 0.07), new THREE.Vector3(sp.fw.x - 0.2, sp.fw.y + 0.02, s * 0.12), 0.012, m.carbon));
  }
  // gearbox casing behind the rear axle, and two flat carbon pillars from it to the main plane
  const gbFront = sp.axleR + 0.12, gbBack = sp.axleR - 0.38;
  const gearbox = add(new THREE.Mesh(new THREE.BoxGeometry(gbFront - gbBack, 0.2, 0.24), m.dark));
  gearbox.position.set((gbFront + gbBack) / 2, 0.34, 0);
  for (const s of [1, -1]) {
    const a = new THREE.Vector2(gbBack + 0.12, 0.42), b = new THREE.Vector2(sp.rw.x - 0.06, sp.rw.y - 0.03);
    const d = b.clone().sub(a);
    const pillar = add(new THREE.Mesh(new THREE.BoxGeometry(0.13, d.length(), 0.018), m.wingCarbon));
    pillar.position.set((a.x + b.x) / 2, (a.y + b.y) / 2, s * 0.09);
    pillar.rotation.z = Math.atan2(-d.x, d.y);
  }

  // wheels + suspension wishbones
  const wheels: CarRig["wheels"] = [];
  const glows: THREE.MeshStandardMaterial[] = [];
  for (const [ax, t] of [[sp.axleF, sp.front], [sp.axleR, sp.rear]] as const) {
    for (const s of [1, -1]) {
      const w = wheel(t.R, t.W, sp.rimRatio, m, !!sp.grooves, !!sp.covers);
      w.obj.position.set(ax, t.R, s * t.z);
      add(w.obj); wheels.push({ obj: w.obj, r: t.R }); glows.push(w.brake);
      const hub = new THREE.Vector3(ax, t.R, s * (t.z - t.W / 2 - 0.02));
      const bodyHalf = ax > 0 ? 0.16 : 0.24;
      for (const [dy, dx] of [[0.08, 0.16], [-0.08, -0.16]] as const) {
        add(tube(new THREE.Vector3(ax + dx, t.R + dy * 0.6, s * bodyHalf), hub.clone().setY(t.R + dy), 0.011, m.carbon));
        add(tube(new THREE.Vector3(ax - dx, t.R + dy * 0.6, s * bodyHalf), hub.clone().setY(t.R + dy), 0.011, m.carbon));
      }
    }
  }

  // exhausts with a glow that pulses with revs
  for (const z of sp.exhaust.z) {
    const exMat = new THREE.MeshStandardMaterial({ color: 0x2a0d03, emissive: 0xff5a1f, emissiveIntensity: 1.2, roughness: 0.4 });
    exMat.userData.base = 1.2;
    const ex = add(new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.06, 0.22, 16, 1, true), exMat));
    ex.rotation.z = Math.PI / 2; ex.position.set(sp.exhaust.x, sp.exhaust.y, z);
    glows.push(exMat);
  }
  return { group: car, wheels, glows, info };
}
