/**
 * The garage: WebGPURenderer (automatic WebGL2 fallback) with a TSL post-processing chain:
 * lens rain + motion blur on camera moves -> depth of field -> bloom -> chromatic aberration
 * (fast scroll only) -> film grain. The wet road is a planar reflector (exact for a flat road,
 * cheaper and steadier than screen-space reflections). Reduced motion and low power skip the
 * post chain and the scroll choreography.
 */
import * as THREE from "three/webgpu";
import {
  Fn, abs, clamp, dot, float, floor, fract, hash, length, mix, mod, mrt, normalView, output, pass,
  positionLocal, positionViewDirection, pow, reflector, screenUV, smoothstep, time, uniform,
  vec2, vec3, velocity, attribute, color as tslColor, Loop, int,
} from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { dof } from "three/addons/tsl/display/DepthOfFieldNode.js";
import { chromaticAberration } from "three/addons/tsl/display/ChromaticAberrationNode.js";
import { film } from "three/addons/tsl/display/FilmNode.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { HDRLoader } from "three/addons/loaders/HDRLoader.js";
import { glowPoints } from "./glowpoints";

/** TSL node values. The bundled typings cannot follow vec3/vec4 changes through the post
 *  chain (bloom, dof and friends return vec4 nodes we read .rgb from), so the chain is typed loosely. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type TNode = any;
import { optionalAsset } from "./assets";
import { sanitiseModel } from "./car";
import { buildCar, type CarId, type CarRig } from "./carkit";
import { asphaltMaps, makeKerbs, makeLamps, makeYachts, wetAsphalt } from "./env";

export interface Garage {
  setScroll(p: number): void;
  /** Page scroll speed in px/s (drives chromatic aberration on fast scroll). */
  setScrollVelocity(v: number): void;
  /** Pointer position over the hero, -1..1 on each axis (paint reflections follow it). */
  setPointer(x: number, y: number): void;
  /** "webgpu" or "webgl2": which backend is drawing. */
  backend(): string;
  setRevSource(fn: () => number): void;
  setLowPower(): void;
  setVisible(v: boolean): void;
  setCar(id: CarId): void;
  render(): void;
  usingModel(): boolean;
  dispose(): void;
}
export interface GarageOptions {
  reduced: boolean;
  onLowPower: () => void;
  /** -1 (left) .. 1 (right): where the car sits as the camera orbits, for audio panning. */
  onPan?: (pan: number) => void;
}

const BG = 0x06070a;
const BASE = import.meta.env.BASE_URL;

function beamMaterial(c: number): THREE.MeshBasicNodeMaterial {
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  m.fog = false;
  const rim = abs(dot(normalView, positionViewDirection));
  const h = clamp(positionLocal.y.div(34), 0, 1);
  const a = pow(rim, 1.6).mul(pow(h.oneMinus(), 1.4)).mul(0.45);
  m.colorNode = tslColor(c).mul(a);
  m.opacityNode = a;
  return m;
}

function makeRain(count: number): THREE.LineSegments {
  const pos = new Float32Array(count * 6);
  const tail = new Float32Array(count * 2);
  for (let i = 0; i < count; i++) {
    const x = (Math.random() - 0.5) * 60, y = Math.random() * 10, z = Math.random() * 18 - 12;
    pos.set([x, y, z, x, y, z], i * 6);
    tail[i * 2] = 0; tail[i * 2 + 1] = 1;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("aTail", new THREE.BufferAttribute(tail, 1));
  const mat = new THREE.LineBasicNodeMaterial({ transparent: true, depthWrite: false });
  mat.fog = false;
  const aTail = attribute<"float">("aTail", "float");
  mat.positionNode = Fn(() => {
    const p = positionLocal;
    const sp = float(9).add(fract(p.x.mul(13.7)).mul(4));
    const y = mod(p.y.sub(time.mul(sp)), 10);
    return vec3(p.x.add(y.mul(0.06)), y.add(aTail.mul(0.55)), p.z);
  })();
  mat.colorNode = vec3(0.72, 0.8, 0.9);
  mat.opacityNode = float(0.03).add(aTail.oneMinus().mul(0.13));
  const rain = new THREE.LineSegments(geo, mat);
  rain.frustumCulled = false;
  return rain;
}

/** Raindrops on the lens: a jittered grid of droplets that refract (offset) the image
 *  behind them, slide down slowly and are replaced over time. Returns a uv offset. */
const lensRain: TNode = Fn(([uvIn, aspect, amount]: TNode[]) => {
  const offset = vec2(0, 0).toVar();
  for (const [cells, speed, seed] of [[9, 0.035, 1.7], [15, 0.06, 4.3]] as const) {
    const grid = vec2(uvIn.x.mul(aspect), uvIn.y).mul(cells);
    const slide = vec2(0, time.mul(speed).mul(cells));
    const g = grid.add(slide);
    const id = floor(g);
    const f = fract(g).sub(0.5);
    const r = hash(id.x.add(id.y.mul(57)).add(seed));
    const life = fract(time.mul(0.07).add(r.mul(7)));
    const centre = vec2(hash(id.x.mul(3.1).add(id.y).add(seed)).sub(0.5).mul(0.6), hash(id.y.mul(2.3).add(id.x).add(seed)).sub(0.5).mul(0.6));
    const d = f.sub(centre);
    const radius = float(0.16).mul(r.mul(0.7).add(0.3)).mul(smoothstep(0, 0.15, life)).mul(smoothstep(1, 0.7, life));
    const inside = smoothstep(radius, radius.mul(0.7), length(d)).mul(r.greaterThan(0.55).select(1, 0));
    offset.addAssign(d.mul(inside).mul(-0.06).div(cells));
  }
  return offset.mul(amount);
});

function makeSkyline(): THREE.Group {
  const g = new THREE.Group();
  const boxMat = new THREE.MeshBasicMaterial({ color: 0x0b0d12 });
  const winPos: number[] = [], winCol: number[] = [];
  const amber = new THREE.Color(0xf5a524), warm = new THREE.Color(0xffd9a0), cool = new THREE.Color(0xb7c7dd);
  const rows = [{ z: -34, hMin: 3, hMax: 8 }, { z: -44, hMin: 6, hMax: 13 }, { z: -56, hMin: 9, hMax: 19 }];
  for (const r of rows) {
    let x = -150;
    while (x < 150) {
      const w = 2.5 + Math.random() * 4.5, h = r.hMin + Math.random() * (r.hMax - r.hMin);
      const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, 3), boxMat);
      b.position.set(x + w / 2, h / 2, r.z); g.add(b);
      for (let wy = 1; wy < h - 0.5; wy += 1.1) for (let wx = -w / 2 + 0.6; wx < w / 2 - 0.3; wx += 0.9) {
        if (Math.random() > 0.42) continue;
        winPos.push(x + w / 2 + wx, wy, r.z + 1.55);
        const c = [amber, warm, cool][Math.floor(Math.random() * 3)];
        winCol.push(c.r, c.g, c.b);
      }
      x += w + 0.4 + Math.random() * 1.2;
    }
  }
  // yacht lights on the harbour
  for (let i = 0; i < 40; i++) {
    winPos.push((Math.random() - 0.5) * 60, 0.3 + Math.random() * 0.8, -22 - Math.random() * 5);
    winCol.push(1, 0.85, 0.6);
  }
  g.add(glowPoints(winPos, winCol, 0.34));
  return g;
}

function makeArmco(): THREE.Group {
  const g = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ color: 0x3a3f48, metalness: 0.8, roughness: 0.4 });
  for (const y of [0.42, 0.72]) {
    const rail = new THREE.Mesh(new THREE.BoxGeometry(70, 0.22, 0.05), mat);
    rail.position.set(0, y, -4.2); g.add(rail);
  }
  const posts = new THREE.InstancedMesh(new THREE.BoxGeometry(0.08, 0.9, 0.08), mat, 36);
  const m = new THREE.Matrix4();
  for (let i = 0; i < 36; i++) { m.setPosition(-35 + i * 2, 0.45, -4.26); posts.setMatrixAt(i, m); }
  g.add(posts);
  return g;
}

const narrowScreen = (): boolean => window.matchMedia("(max-width: 700px)").matches;

export async function createGarage(host: HTMLElement, opts: GarageOptions): Promise<Garage> {
  const reduced = opts.reduced;
  const forceLow = new URLSearchParams(location.search).get("fx") === "low";
  let lowPower = reduced || forceLow;
  const forceWebGL = new URLSearchParams(location.search).get("gpu") === "webgl";
  const renderer = new THREE.WebGPURenderer({ antialias: true, powerPreference: "high-performance", forceWebGL });
  await renderer.init();
  const backendName = (renderer.backend as { isWebGPUBackend?: boolean }).isWebGPUBackend ? "webgpu" : "webgl2";
  host.dataset.backend = backendName;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, narrowScreen() ? 1.5 : 2));
  renderer.setClearColor(BG);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  host.appendChild(renderer.domElement);
  renderer.domElement.setAttribute("aria-hidden", "true");

  // post-processing inputs (set every frame / on resize)
  const mbAmount = uniform(0), caAmount = uniform(0), rainAmount = uniform(1), focus = uniform(8.2);
  const aspectU = uniform(1);
  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(BG, 0.021);
  const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 200);
  const narrow = () => host.clientWidth / Math.max(1, host.clientHeight) < 0.9;
  const baseCam = () => (narrow() ? new THREE.Vector3(0.5, 1.2, 13.5) : new THREE.Vector3(0.4, 1.25, 8.2));
  camera.position.copy(baseCam());
  // push the car into the lower part of the frame so it sits under the headline, as in the design
  const frame = () => {
    const w = host.clientWidth, h = host.clientHeight;
    camera.fov = narrow() ? 50 : 36;
    const copy = host.parentElement?.querySelector<HTMLElement>(".hero-copy");
    const copyBottom = copy ? copy.getBoundingClientRect().bottom - host.getBoundingClientRect().top : h * 0.6;
    // keep clear of the car switcher when it sits centred under the car (tablet / phone layout)
    const ui = host.parentElement?.querySelector<HTMLElement>(".showroom");
    let floor = h, xoff = 0;
    if (ui) {
      const r = ui.getBoundingClientRect(), hr = host.getBoundingClientRect();
      if (r.left - hr.left < w * 0.4) floor = r.top - hr.top - 10;
      else xoff = Math.min(w * 0.08, Math.max(0, r.width - (w - r.left + hr.left) * 0) * 0.45); // switcher on the right: nudge the car left
    }
    const frac = Math.min(0.88, (copyBottom + (floor - copyBottom) * (narrow() ? 0.52 : 0.45)) / h);
    camera.setViewOffset(w, h, xoff, (0.5 - frac) * h, w, h);
    // pull the camera back until the whole car (about 1.4 m tall with wheels and wing, seen
    // slightly from above) fits in the space between the copy and the fold / switcher
    const space = Math.max(80, Math.min(floor, h) - copyBottom);
    const tanHalf = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const base = baseCam();
    const baseDist = base.distanceTo(controls.target);
    const need = (1.45 * h) / (2 * tanHalf * space * 0.86);
    const dist = Math.min(baseDist * 1.7, Math.max(baseDist, need));
    const dir = base.sub(controls.target).normalize();
    camera.position.copy(controls.target).addScaledVector(dir, dist);
  };

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0.55, 0);
  controls.enableDamping = true; controls.dampingFactor = 0.06;
  controls.enablePan = false; controls.minDistance = 4.5; controls.maxDistance = 18;
  controls.minPolarAngle = 0.95; controls.maxPolarAngle = 1.5;
  controls.autoRotate = !reduced; controls.autoRotateSpeed = 0.5;
  let idleTimer = 0;
  controls.addEventListener("start", () => { controls.autoRotate = false; window.clearTimeout(idleTimer); });
  controls.addEventListener("end", () => { if (reduced) return; idleTimer = window.setTimeout(() => { controls.autoRotate = true; }, 4500); });

  // image-based light: the Poly Haven "Shanghai Bund" night-city HDRI (CC0), 512x256
  const ENV_ROT = 1.2;
  new HDRLoader().load(`${BASE}env/shanghai_bund_512.hdr`, (hdr) => {
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    scene.environment = hdr;
    scene.environmentIntensity = 0.55;
    scene.environmentRotation.y = ENV_ROT;
    requestRender();
  });
  // lights
  scene.add(new THREE.HemisphereLight(0x8aa2c4, 0x14161c, 1.6));
  const key = new THREE.SpotLight(0xf5a524, 900, 60, 0.6, 0.7); key.position.set(-8, 7, 5); key.target.position.set(0, 0.5, 0); scene.add(key, key.target);
  const rim = new THREE.SpotLight(0xdfe8f5, 700, 60, 0.6, 0.7); rim.position.set(9, 6, -5); rim.target.position.set(0, 0.6, 0); scene.add(rim, rim.target);
  const fill = new THREE.DirectionalLight(0xb9c6da, 1.1); fill.position.set(3, 4, 9); scene.add(fill);
  const glow = new THREE.PointLight(0xff5a1f, 0, 6, 2); glow.position.set(-2.4, 0.5, 0); scene.add(glow);

  // cars: three original procedural cars in a showroom rig; /models/car.glb (if listed) replaces the 1984 car
  const rig = new THREE.Group();
  scene.add(rig);
  const built = new Map<CarId, CarRig>();
  const getCar = (id: CarId): CarRig => {
    let c = built.get(id);
    if (!c) { c = buildCar(id); built.set(id, c); }
    return c;
  };
  let current: CarRig = getCar("1984");
  rig.add(current.group);
  let incoming: CarRig | null = null, outgoing: CarRig | null = null, swapStart = 0;
  const SWAP_OUT = 0.85, SWAP_IN = 1.25, DRIVE = 16;
  let modelLoaded = false;
  void (async () => {
    try {
      if (!(await optionalAsset("carGlb"))) return; // set true in public/assets.json once car.glb is added
      const res = await fetch(`${BASE}models/car.glb`);
      if (!res.ok) return;
      const buf = await res.arrayBuffer();
      if (new TextDecoder().decode(buf.slice(0, 4)) !== "glTF") return;
      // loaders are only fetched when a car.glb is listed (keeps them out of the scene chunk)
      const [{ GLTFLoader }, { DRACOLoader }] = await Promise.all([
        import("three/addons/loaders/GLTFLoader.js"), import("three/addons/loaders/DRACOLoader.js"),
      ]);
      const draco = new DRACOLoader(); draco.setDecoderPath(`${BASE}draco/`);
      const loader = new GLTFLoader(); loader.setDRACOLoader(draco);
      const gltf = await loader.parseAsync(buf, `${BASE}models/`);
      sanitiseModel(gltf.scene);
      const g = new THREE.Group(); g.add(gltf.scene);
      const licensed: CarRig = { group: g, wheels: [], glows: [], info: getCar("1984").info };
      if (current.info.id === "1984" && !incoming) { rig.remove(current.group); current = licensed; rig.add(g); }
      built.set("1984", licensed); modelLoaded = true;
      draco.dispose(); requestRender();
    } catch (e) { console.warn("car.glb could not be loaded; using the procedural car.", e); }
  })();

  function setCar(id: CarId): void {
    if (id === (incoming ?? current).info.id) return;
    const next = getCar(id);
    if (lowPower || reduced) {
      rig.remove(current.group); current = next; next.group.position.set(0, 0, 0); rig.add(next.group); requestRender(); return;
    }
    if (incoming) { rig.remove(current.group); current = incoming; }
    outgoing = current; incoming = next; swapStart = performance.now();
    next.group.position.set(-DRIVE, 0, 0); rig.add(next.group);
  }
  const spin = (c: CarRig, dx: number): void => { for (const w of c.wheels) w.obj.rotation.z -= dx / w.r; };
  const easeIn = (t: number): number => t * t * t, easeOut = (t: number): number => 1 - (1 - t) ** 3;

  // world
  scene.add(makeSkyline(), makeArmco(), makeKerbs(), makeLamps(), makeYachts());
  let mirror: THREE.Mesh | null = null;
  let reflection: ReturnType<typeof reflector> | null = null;
  const floorDim = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), wetAsphalt()); // puddles let the mirror through
  floorDim.rotation.x = -Math.PI / 2; floorDim.position.y = 0.002;
  const dryFloor = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), new THREE.MeshStandardMaterial({ color: 0x101216, roughness: 0.75, metalness: 0.05, envMapIntensity: 0.1, ...asphaltMaps() }));
  dryFloor.rotation.x = -Math.PI / 2;
  const buildMirror = (): void => {
    reflection = reflector({ resolutionScale: narrowScreen() ? 0.35 : 0.5 });
    reflection.target.rotateX(-Math.PI / 2);
    const mat = new THREE.MeshBasicNodeMaterial();
    mat.colorNode = reflection.rgb.mul(tslColor(0x59606c));
    mirror = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), mat);
    mirror.rotation.x = -Math.PI / 2;
    scene.add(reflection.target, mirror, floorDim);
  };
  if (lowPower) scene.add(dryFloor); else buildMirror();

  // searchlight beams
  const beams = new THREE.Group();
  const mkBeam = (x: number, z: number, color: number, tilt: number): THREE.Mesh => {
    const geo = new THREE.ConeGeometry(3.4, 34, 40, 1, true);
    geo.rotateX(Math.PI); geo.translate(0, 17, 0);
    const m = new THREE.Mesh(geo, beamMaterial(color));
    m.position.set(x, 0, z); m.rotation.z = tilt; m.userData.tilt = tilt; return m;
  };
  const beamL = mkBeam(-7, -9, 0xf5a524, -0.22), beamR = mkBeam(7, -9, 0xdfe6f2, 0.22);
  beams.add(beamL, beamR);
  if (!lowPower) scene.add(beams);

  // rain
  const rainCount = narrow() ? 3200 : 7500;
  const rain = makeRain(rainCount);
  if (!lowPower) scene.add(rain);

  // sizing
  const resize = (): void => {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h; frame(); camera.updateProjectionMatrix();
    aspectU.value = w / h;
  };
  resize();
  const ro = new ResizeObserver(() => { resize(); requestRender(); });
  ro.observe(host);

  // scroll choreography (hero progress 0..1): side profile -> low 3/4 front (0..0.45) ->
  // rising overhead as the page hands over to the Furnace (0.45..1). Off for reduced motion.
  let scrollP = 0, userPhi = controls.getPolarAngle();
  const sph = new THREE.Spherical(), offset = new THREE.Vector3();
  const smooth = (t: number): number => t * t * (3 - 2 * t);
  const applyScroll = (): void => {
    if (reduced) return;
    if (scrollP <= 0.001) { userPhi = controls.getPolarAngle(); controls.minPolarAngle = 0.95; rig.rotation.y = 0; return; }
    const a = smooth(Math.min(1, scrollP / 0.45)), b = smooth(Math.max(0, (scrollP - 0.45) / 0.55));
    rig.rotation.y = -0.75 * a;
    const phi = b > 0 ? 1.42 + (0.24 - 1.42) * b : userPhi + (1.42 - userPhi) * a;
    controls.minPolarAngle = Math.min(0.95, phi);
    offset.copy(camera.position).sub(controls.target);
    sph.setFromVector3(offset); sph.phi = phi;
    camera.position.copy(controls.target).add(offset.setFromSpherical(sph));
  };

  // ---------- post-processing (TSL) ----------
  const desktop = !narrowScreen();
  let pipeline: THREE.RenderPipeline | null = null;
  const buildPipeline = (): void => {
    const scenePass = pass(scene, camera);
    scenePass.setMRT(mrt({ output, velocity }));
    const beauty = scenePass.getTextureNode("output");
    const vel = scenePass.getTextureNode("velocity");
    // lens rain refraction + motion blur along the camera's motion vectors, one pass
    const lensAndBlur = Fn(() => {
      const uvR = screenUV.add(lensRain(screenUV, aspectU, rainAmount)).toVar();
      const v = vel.sample(uvR).xy.mul(mbAmount);
      const acc = vec3(0).toVar();
      const N = desktop ? 8 : 4;
      Loop({ start: int(0), end: int(N) }, ({ i }) => {
        const t = float(i).div(N - 1).sub(0.5);
        acc.addAssign(beauty.sample(uvR.sub(v.mul(t))).rgb);
      });
      return acc.div(N);
    })();
    let node: TNode = lensAndBlur;
    if (desktop) node = (dof(node, scenePass.getViewZNode(), focus, float(7), float(0.9)) as TNode).rgb;
    node = node.add(bloom(node, 0.28, 0.3, 0.86).rgb);
    if (desktop) node = (chromaticAberration(node, caAmount, vec2(0.5, 0.5), float(1.05)) as TNode).rgb;
    node = (film(node, float(0.18)) as TNode).rgb;
    // gentle vignette
    const vig = smoothstep(float(0.95), float(0.25), length(screenUV.sub(0.5)));
    pipeline = new THREE.RenderPipeline(renderer);
    pipeline.outputNode = node.mul(mix(float(0.72), float(1), vig));
  };
  if (!lowPower) buildPipeline();
  host.dataset.post = pipeline ? "on" : "off";
  const prevCam = new THREE.Vector3().copy(camera.position);
  let scrollVel = 0, pointerX = 0, pointerY = 0, envRot = 0, lastPan = 2;

  let revFn: () => number = () => 0;
  let running = false, visible = true, raf = 0, last = performance.now();
  const t00 = performance.now();
  let frames = 0, acc = 0, slowSeconds = 0, midSeconds = 0, watchStart = performance.now();
  let watching = !reduced && new URLSearchParams(location.search).get("fx") !== "high"; // ?fx=high skips the FPS watchdog (testing)

  const draw = (): void => {
    const t = (performance.now() - t00) / 1000;
    const rev = revFn();
    beamL.rotation.z = beamL.userData.tilt + Math.sin(t * 0.22) * 0.32;
    beamR.rotation.z = beamR.userData.tilt + Math.sin(t * 0.19 + 2) * 0.32;
    beamL.rotation.x = Math.cos(t * 0.17) * 0.12; beamR.rotation.x = Math.cos(t * 0.15 + 1) * 0.12;
    // showroom swap: the old car drives out forward, the next one rolls in and settles
    if (incoming && outgoing) {
      const e = (performance.now() - swapStart) / 1000;
      const px = outgoing.group.position.x;
      outgoing.group.position.x = DRIVE * easeIn(Math.min(1, e / SWAP_OUT));
      spin(outgoing, outgoing.group.position.x - px);
      const k = Math.max(0, Math.min(1, (e - SWAP_OUT * 0.55) / SWAP_IN));
      const nx = incoming.group.position.x;
      incoming.group.position.x = -DRIVE * (1 - easeOut(k));
      spin(incoming, incoming.group.position.x - nx);
      if (e >= SWAP_OUT) rig.remove(outgoing.group);
      if (k >= 1) { rig.remove(outgoing.group); outgoing.group.position.x = 0; current = incoming; incoming = outgoing = null; }
    }
    // revving: shake + exhaust and brake glow
    const shake = rev * 0.012;
    current.group.position.y = (Math.random() - 0.5) * shake * 0.5;
    current.group.position.z = (Math.random() - 0.5) * shake;
    const flick = rev * (0.7 + Math.random() * 0.3);
    glow.intensity = flick * 14;
    for (const m of current.glows) m.emissiveIntensity = (m.userData.base as number ?? 0.3) + flick * 5;
    applyScroll();
    controls.update();
    // paint reflections follow the pointer (the HDRI turns a little under the car)
    envRot += (pointerX * 0.5 - envRot) * 0.06;
    scene.environmentRotation.y = 1.2 + envRot;
    key.position.x = -8 + pointerX * 3; key.position.y = 7 - pointerY * 1.5;
    // camera speed -> motion blur; page scroll speed -> chromatic aberration
    const speed = camera.position.distanceTo(prevCam); prevCam.copy(camera.position);
    mbAmount.value += (Math.min(1, speed * 6) - mbAmount.value) * 0.25;
    caAmount.value += (Math.min(1.4, Math.max(0, (Math.abs(scrollVel) - 1400) / 1600)) - caAmount.value) * 0.2;
    scrollVel *= 0.9;
    focus.value = camera.position.distanceTo(controls.target);
    // stereo pan: the car is to the camera's left or right as it orbits
    if (opts.onPan) {
      const pan = Math.sin(controls.getAzimuthalAngle()) * -0.6;
      if (Math.abs(pan - lastPan) > 0.02) { lastPan = pan; opts.onPan(pan); }
    }
    if (pipeline && !lowPower) pipeline.render(); else renderer.render(scene, camera);
  };

  const loop = (now: number): void => {
    raf = requestAnimationFrame(loop);
    const dt = now - last; last = now;
    draw();
    // adaptive quality: under 50 fps for 3 s drops the post chain (rain and reflections stay);
    // the low-power fallback comes only when it stays under 30 fps for 3 s in a row
    if (watching && now - watchStart > 700 && dt < 1000) {
      frames++; acc += dt;
      if (acc >= 1000) {
        const fps = (frames * 1000) / acc;
        midSeconds = fps < 50 ? midSeconds + 1 : 0;
        slowSeconds = fps < 30 ? slowSeconds + 1 : 0;
        if (pipeline && midSeconds >= 3) { pipeline.dispose(); pipeline = null; midSeconds = 0; host.dataset.post = "off"; }
        if (slowSeconds >= 3) { watching = false; setLowPower(); opts.onLowPower(); }
        frames = 0; acc = 0;
      }
    }
  };
  const start = (): void => { if (!running && visible && !lowPower) { running = true; last = performance.now(); raf = requestAnimationFrame(loop); } };
  const stop = (): void => { running = false; cancelAnimationFrame(raf); };

  let pending = false;
  function requestRender(): void {
    if (!lowPower) return; // loop handles it
    if (pending) return; pending = true;
    requestAnimationFrame(() => { pending = false; draw(); });
  }
  controls.addEventListener("change", requestRender);

  function setLowPower(): void {
    if (lowPower && !running) return;
    lowPower = true; stop();
    scene.remove(rain, beams);
    if (mirror) { scene.remove(mirror, floorDim); if (reflection) scene.remove(reflection.target); reflection?.dispose(); mirror = null; reflection = null; }
    pipeline?.dispose(); pipeline = null;
    scene.add(dryFloor);
    controls.autoRotate = false; controls.enableDamping = false;
    requestRender();
  }

  // compile every pipeline off the main thread first (KHR_parallel_shader_compile on WebGL2)
  try { await renderer.compileAsync(scene, camera); } catch { /* first frame compiles instead */ }
  if (lowPower) requestRender(); else start();
  // keep static frame correct after glb swap / scroll
  const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) { start(); requestRender(); } else stop(); }, { threshold: 0 });
  io.observe(host);

  return {
    setScroll(p) { scrollP = Math.max(0, Math.min(1, p)); requestRender(); },
    setScrollVelocity(v) { scrollVel = v; },
    setPointer(x, y) { pointerX = x; pointerY = y; if (lowPower) requestRender(); },
    backend: () => backendName,
    setRevSource(fn) { revFn = fn; },
    setLowPower,
    setVisible(v) { visible = v; v ? start() : stop(); },
    render: requestRender,
    setCar,
    usingModel: () => modelLoaded,
    dispose() { stop(); ro.disconnect(); io.disconnect(); controls.dispose(); pipeline?.dispose(); renderer.dispose(); renderer.domElement.remove(); },
  };
}
