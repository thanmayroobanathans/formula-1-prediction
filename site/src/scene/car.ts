/* An unbranded 2026-style test car, built from code (no model files, no team livery).
   Units: metres. x = forward (nose at +x), y = up, z = left/right. */
import * as THREE from "three";

type Station = { x: number; w: number; top: number; bot: number; y: number; n?: number };

/** A smooth body through cross-sections ("stations"): each a super-ellipse of half-width w,
 *  height above/below the centre line y, squareness n (2 = ellipse, 4+ = boxy). */
export function loft(stations: Station[], ring = 36, steps = 90): THREE.BufferGeometry {
  const curve = (pick: (s: Station) => number) =>
    new THREE.CatmullRomCurve3(stations.map((s) => new THREE.Vector3(s.x, pick(s), 0)), false, "centripetal");
  const cw = curve((s) => s.w), ct = curve((s) => s.top), cb = curve((s) => s.bot);
  const cy = curve((s) => s.y), cn = curve((s) => s.n ?? 2.6);
  const pos: number[] = [], idx: number[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const x = cw.getPoint(t).x, w = cw.getPoint(t).y, top = ct.getPoint(t).y, bot = cb.getPoint(t).y;
    const yc = cy.getPoint(t).y, n = cn.getPoint(t).y;
    for (let j = 0; j < ring; j++) {
      const a = (j / ring) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a);
      const z = w * Math.sign(c) * Math.abs(c) ** (2 / n);
      const y = yc + (s >= 0 ? top : bot) * Math.sign(s) * Math.abs(s) ** (2 / n);
      pos.push(x, y, z);
    }
  }
  for (let i = 0; i < steps; i++) for (let j = 0; j < ring; j++) {
    const a = i * ring + j, b = i * ring + ((j + 1) % ring), c = a + ring, d = b + ring;
    idx.push(a, c, b, b, c, d);
  }
  const capStart = pos.length / 3, capEnd = capStart + 1;   // close both ends
  const first = stations[0], last = stations[stations.length - 1];
  pos.push(first.x, first.y, 0, last.x, last.y, 0);
  for (let j = 0; j < ring; j++) {
    idx.push(capStart, (j + 1) % ring, j);
    idx.push(capEnd, steps * ring + j, steps * ring + ((j + 1) % ring));
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** A wing element: a cambered aerofoil extruded across the car. */
function wing(chord: number, span: number, thick = 0.12, camber = 0.06): THREE.BufferGeometry {
  const s = new THREE.Shape();
  const pts = 24;
  for (let i = 0; i <= pts; i++) {            // upper surface, LE -> TE
    const x = 1 - Math.cos((i / pts) * Math.PI / 2) ** 1;
    const yt = 5 * thick * (0.2969 * Math.sqrt(x) - 0.126 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4);
    const yc = camber * 4 * x * (1 - x);
    if (i === 0) s.moveTo(0, 0); else s.lineTo(-x * chord, (yc + yt) * chord);
  }
  for (let i = pts; i >= 0; i--) {
    const x = 1 - Math.cos((i / pts) * Math.PI / 2);
    const yt = 5 * thick * (0.2969 * Math.sqrt(x) - 0.126 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4);
    const yc = camber * 4 * x * (1 - x);
    s.lineTo(-x * chord, (yc - yt) * chord);
  }
  const g = new THREE.ExtrudeGeometry(s, { depth: span, bevelEnabled: false, steps: 1 });
  g.translate(0, 0, -span / 2);
  return g;
}

/** A tyre: a rounded profile spun around the axle (axis = z). */
function tyre(radius: number, width: number): THREE.BufferGeometry {
  const r0 = radius * 0.64, pts: THREE.Vector2[] = [];
  const shoulder = width * 0.22;
  for (let i = 0; i <= 12; i++) {             // sidewall in, round shoulder, tread, shoulder, sidewall out
    const a = (i / 12) * Math.PI / 2;
    pts.push(new THREE.Vector2(radius - shoulder + shoulder * Math.sin(a), -width / 2 + shoulder - shoulder * Math.cos(a)));
  }
  for (let i = 0; i <= 12; i++) {
    const a = Math.PI / 2 + (i / 12) * Math.PI / 2;
    pts.push(new THREE.Vector2(radius - shoulder + shoulder * Math.sin(a), width / 2 - shoulder - shoulder * Math.cos(a)));
  }
  pts.unshift(new THREE.Vector2(r0, -width / 2 + 0.01));
  pts.push(new THREE.Vector2(r0, width / 2 - 0.01));
  const g = new THREE.LatheGeometry(pts, 72);
  g.rotateX(Math.PI / 2);
  return g;
}

/** Procedural carbon-fibre weave (colour + roughness), drawn once on a canvas. */
export function carbonTextures(): { map: THREE.CanvasTexture; rough: THREE.CanvasTexture } {
  const size = 256, cell = 16;
  const draw = (fn: (x: number, y: number, warp: boolean) => string) => {
    const c = document.createElement("canvas");
    c.width = c.height = size;
    const ctx = c.getContext("2d")!;
    for (let y = 0; y < size; y += cell) for (let x = 0; x < size; x += cell) {
      const warp = ((x + y) / cell) % 2 === 0;
      ctx.fillStyle = fn(x, y, warp);
      ctx.fillRect(x, y, cell, cell);
      ctx.fillStyle = "rgba(0,0,0,0.25)";
      if (warp) ctx.fillRect(x, y, cell, 1); else ctx.fillRect(x, y, 1, cell);
    }
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(10, 10);
    t.anisotropy = 8;
    return t;
  };
  const map = draw((_x, _y, warp) => (warp ? "#26292e" : "#17191c"));
  map.colorSpace = THREE.SRGBColorSpace;
  const rough = draw((_x, _y, warp) => (warp ? "#5a5a5a" : "#8a8a8a"));
  return { map, rough };
}

export type Car = { group: THREE.Group; wheels: THREE.Object3D[]; rainLight: THREE.Mesh };

export function buildCar(accent = "#B26BFF"): Car {
  const car = new THREE.Group();
  const { map, rough } = carbonTextures();
  const paint = new THREE.MeshPhysicalMaterial({ color: "#23272d", metalness: 0.6, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.05 });
  const carbon = new THREE.MeshPhysicalMaterial({ map, roughnessMap: rough, roughness: 0.55, metalness: 0.2, clearcoat: 0.7, clearcoatRoughness: 0.2 });
  const black = new THREE.MeshStandardMaterial({ color: "#07080a", roughness: 0.6 });
  const rubber = new THREE.MeshStandardMaterial({ color: "#0b0c0e", roughness: 0.82 });
  const metal = new THREE.MeshStandardMaterial({ color: "#9aa3ad", metalness: 1, roughness: 0.28 });
  const titanium = new THREE.MeshStandardMaterial({ color: "#5b6169", metalness: 1, roughness: 0.4 });
  const stripe = new THREE.MeshStandardMaterial({ color: accent, emissive: accent, emissiveIntensity: 0.12, roughness: 0.4 });
  const add = (g: THREE.BufferGeometry, m: THREE.Material, cast = true) => {
    const mesh = new THREE.Mesh(g, m);
    mesh.castShadow = cast;
    mesh.receiveShadow = true;
    car.add(mesh);
    return mesh;
  };

  // monocoque, nose, engine cover and gearbox in one surface
  add(loft([
    { x: 2.95, w: 0.05, top: 0.04, bot: 0.035, y: 0.2, n: 2.2 },
    { x: 2.55, w: 0.12, top: 0.075, bot: 0.06, y: 0.23 },
    { x: 1.9, w: 0.2, top: 0.13, bot: 0.085, y: 0.3 },
    { x: 1.3, w: 0.26, top: 0.18, bot: 0.1, y: 0.36, n: 3 },
    { x: 0.7, w: 0.31, top: 0.2, bot: 0.13, y: 0.41, n: 3.2 },
    { x: 0.2, w: 0.35, top: 0.2, bot: 0.15, y: 0.43, n: 3.4 },
    { x: -0.4, w: 0.36, top: 0.19, bot: 0.16, y: 0.43, n: 3.4 },
    { x: -0.85, w: 0.3, top: 0.36, bot: 0.16, y: 0.47, n: 2.8 },
    { x: -1.4, w: 0.24, top: 0.29, bot: 0.16, y: 0.46, n: 2.6 },
    { x: -2.0, w: 0.15, top: 0.18, bot: 0.14, y: 0.4 },
    { x: -2.5, w: 0.1, top: 0.1, bot: 0.1, y: 0.33 },
    { x: -2.72, w: 0.06, top: 0.06, bot: 0.06, y: 0.31 },
  ]), paint);

  // sidepods, a "coke bottle" taper towards the rear
  for (const side of [1, -1]) {
    const pod = add(loft([
      { x: 0.35, w: 0.05, top: 0.1, bot: 0.06, y: 0.3, n: 4 },
      { x: 0.15, w: 0.27, top: 0.16, bot: 0.1, y: 0.3, n: 4 },
      { x: -0.35, w: 0.3, top: 0.17, bot: 0.12, y: 0.29, n: 3.5 },
      { x: -1.1, w: 0.2, top: 0.11, bot: 0.12, y: 0.24, n: 3 },
      { x: -1.8, w: 0.04, top: 0.04, bot: 0.06, y: 0.2, n: 2.5 },
    ], 28, 60), paint);
    pod.position.z = side * 0.48;
    const inlet = add(new THREE.BoxGeometry(0.04, 0.2, 0.36), black, false);
    inlet.position.set(0.17, 0.32, side * 0.5);
    inlet.scale.z = 1.4;
  }

  // cockpit opening, driver's helmet, airbox
  const cockpit = add(new THREE.SphereGeometry(1, 32, 16), black, false);
  cockpit.scale.set(0.5, 0.06, 0.26);
  cockpit.position.set(-0.15, 0.62, 0);
  const helmet = add(new THREE.SphereGeometry(0.145, 32, 24), new THREE.MeshPhysicalMaterial({ color: "#7d848d", roughness: 0.3, clearcoat: 1 }));
  helmet.position.set(-0.32, 0.72, 0);
  const visor = add(new THREE.SphereGeometry(0.147, 32, 12, -0.9, 1.8, 1.05, 0.5), new THREE.MeshPhysicalMaterial({ color: "#101418", metalness: 0.9, roughness: 0.05, clearcoat: 1 }), false);
  visor.position.copy(helmet.position);
  const airbox = add(new THREE.SphereGeometry(1, 24, 12), black, false);
  airbox.scale.set(0.02, 0.11, 0.11);
  airbox.position.set(-0.66, 0.82, 0);

  // halo: titanium hoop with a central pillar
  const hoop = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-0.55, 0.6, 0.31), new THREE.Vector3(-0.25, 0.76, 0.32), new THREE.Vector3(0.12, 0.83, 0.2),
    new THREE.Vector3(0.22, 0.84, 0), new THREE.Vector3(0.12, 0.83, -0.2), new THREE.Vector3(-0.25, 0.76, -0.32),
    new THREE.Vector3(-0.55, 0.6, -0.31)]);
  add(new THREE.TubeGeometry(hoop, 80, 0.022, 12), titanium);
  add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([new THREE.Vector3(0.22, 0.84, 0), new THREE.Vector3(0.42, 0.74, 0), new THREE.Vector3(0.55, 0.6, 0)]), 24, 0.02, 10), titanium);

  // accent stripe along the nose: the only colour on the car
  const stripeCurve = new THREE.CatmullRomCurve3([new THREE.Vector3(2.7, 0.29, 0), new THREE.Vector3(1.6, 0.49, 0), new THREE.Vector3(0.65, 0.615, 0)]);
  add(new THREE.TubeGeometry(stripeCurve, 60, 0.012, 8), stripe, false);

  // floor and its edges
  const floorShape = new THREE.Shape();
  floorShape.moveTo(1.15, 0.3); floorShape.lineTo(0.6, 0.86); floorShape.lineTo(-1.3, 0.86);
  floorShape.lineTo(-2.25, 0.55); floorShape.lineTo(-2.25, -0.55); floorShape.lineTo(-1.3, -0.86);
  floorShape.lineTo(0.6, -0.86); floorShape.lineTo(1.15, -0.3); floorShape.closePath();
  const floor = add(new THREE.ExtrudeGeometry(floorShape, { depth: 0.025, bevelEnabled: false }), carbon);
  floor.rotation.x = Math.PI / 2;
  floor.position.y = 0.075;

  // front wing: three elements and endplates
  const fw = [[0.32, 2.78, 0.1, -0.06], [0.22, 2.55, 0.15, -0.22], [0.16, 2.42, 0.21, -0.38]];
  for (const [chord, x, y, tilt] of fw) {
    const el = add(wing(chord, 1.9), carbon);
    el.position.set(x, y, 0);
    el.rotation.z = tilt;
  }
  for (const side of [1, -1]) {
    const plate = add(new THREE.BoxGeometry(0.46, 0.2, 0.012), carbon);
    plate.position.set(2.6, 0.17, side * 0.95);
  }
  // rear wing: main plane, flap, beam wing, endplates, swan-neck pylon
  const main = add(wing(0.34, 1.0, 0.13, 0.08), carbon);
  main.position.set(-2.38, 0.88, 0); main.rotation.z = -0.12;
  const flap = add(wing(0.2, 1.0, 0.1, 0.08), carbon);
  flap.position.set(-2.62, 0.99, 0); flap.rotation.z = -0.55;
  const beam = add(wing(0.18, 0.9, 0.12, 0.05), carbon);
  beam.position.set(-2.5, 0.47, 0); beam.rotation.z = -0.15;
  for (const side of [1, -1]) {
    const plate = add(new THREE.BoxGeometry(0.62, 0.62, 0.014), carbon);
    plate.position.set(-2.55, 0.78, side * 0.51);
  }
  add(new THREE.BoxGeometry(0.06, 0.42, 0.03), carbon).position.set(-2.4, 0.68, 0);

  // rain light: blinks in the wet (stage.ts drives it)
  const rainLight = add(new THREE.BoxGeometry(0.03, 0.05, 0.12),
    new THREE.MeshStandardMaterial({ color: "#ff2a2a", emissive: "#ff2a2a", emissiveIntensity: 4 }), false);
  rainLight.position.set(-2.74, 0.36, 0);

  // mirrors on stalks
  for (const side of [1, -1]) {
    const m = add(new THREE.BoxGeometry(0.1, 0.06, 0.16), paint);
    m.position.set(0.5, 0.66, side * 0.47);
    add(new THREE.CylinderGeometry(0.008, 0.008, 0.16), carbon).position.set(0.5, 0.6, side * 0.4);
  }

  // wheels, uprights and wishbones
  const wheels: THREE.Object3D[] = [];
  const corners: [number, number, number, number][] = [[1.75, 0.83, 0.36, 0.31], [-1.67, 0.8, 0.36, 0.4]];
  for (const [x, track, r, width] of corners) for (const side of [1, -1]) {
    const wheel = new THREE.Group();
    const t = new THREE.Mesh(tyre(r, width), rubber);
    t.castShadow = true;
    wheel.add(t);
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.64, r * 0.64, width * 0.9, 48, 1, true), metal);
    rim.rotation.x = Math.PI / 2;
    wheel.add(rim);
    const face = new THREE.Mesh(new THREE.CircleGeometry(r * 0.64, 48), titanium);
    face.position.z = side * width * 0.44;
    if (side < 0) face.rotation.y = Math.PI;
    wheel.add(face);
    for (let k = 0; k < 10; k++) {         // spokes on the visible face
      const spoke = new THREE.Mesh(new THREE.BoxGeometry(0.02, r * 0.56, 0.012), metal);
      spoke.position.set(0, 0, side * width * 0.45);
      spoke.rotation.z = (k / 10) * Math.PI * 2;
      spoke.translateY(r * 0.3);
      wheel.add(spoke);
    }
    const nut = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.03, 6), stripe);
    nut.rotation.x = Math.PI / 2;
    nut.position.z = side * width * 0.47;
    wheel.add(nut);
    wheel.position.set(x, r, side * track);
    car.add(wheel);
    wheels.push(wheel);
    for (const [dy, dx] of [[0.06, 0.18], [0.06, -0.18], [0.26, 0.15], [0.26, -0.15]]) {
      const from = new THREE.Vector3(x + dx, r - 0.1 + dy, side * 0.24);
      const to = new THREE.Vector3(x, r - 0.1 + dy, side * (track - width * 0.42));
      const arm = add(new THREE.CylinderGeometry(0.012, 0.012, from.distanceTo(to), 8), carbon);
      arm.position.copy(from).add(to).multiplyScalar(0.5);
      arm.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), to.clone().sub(from).normalize());
    }
  }
  return { group: car, wheels, rainLight };
}
