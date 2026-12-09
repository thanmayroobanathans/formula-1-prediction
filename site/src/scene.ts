import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { Reflector } from "three/addons/objects/Reflector.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { optionalAsset } from "./assets";
import { sanitiseModel } from "./car";
import { buildCar, type CarId, type CarRig } from "./carkit";
import { makeKerbs, makeLamps, makeYachts, wetAsphalt } from "./env";

export interface Garage {
  setScroll(p: number): void;
  setRevSource(fn: () => number): void;
  setLowPower(): void;
  setVisible(v: boolean): void;
  setCar(id: CarId): void;
  render(): void;
  usingModel(): boolean;
  dispose(): void;
}
export interface GarageOptions { reduced: boolean; onLowPower: () => void }

const BG = 0x06070a;
const BASE = import.meta.env.BASE_URL;

function beamMaterial(color: number): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uColor: { value: new THREE.Color(color) }, uHeight: { value: 34 } },
    vertexShader: `varying vec3 vN; varying float vH; varying vec3 vV; uniform float uHeight;
      void main(){ vN = normalize(normalMatrix*normal); vH = position.y/uHeight;
        vec4 mv = modelViewMatrix*vec4(position,1.0); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `varying vec3 vN; varying float vH; varying vec3 vV; uniform vec3 uColor;
      void main(){ float rim = abs(dot(normalize(vN), normalize(vV)));
        float a = pow(rim,1.6) * pow(clamp(1.0-vH,0.0,1.0),1.4) * 0.62;
        gl_FragColor = vec4(uColor*a, a); }`,
  });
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
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false,
    uniforms: { uTime: { value: 0 } },
    vertexShader: `attribute float aTail; uniform float uTime; varying float vA;
      void main(){ vec3 p = position; float sp = 9.0 + fract(p.x*13.7)*4.0;
        p.y = mod(p.y - uTime*sp, 10.0); p.x += (p.y)*0.06; p.y += aTail*0.55; vA = 0.05 + (1.0-aTail)*0.22;
        gl_Position = projectionMatrix*modelViewMatrix*vec4(p,1.0); }`,
    fragmentShader: `varying float vA; void main(){ gl_FragColor = vec4(0.72,0.8,0.9,vA); }`,
  });
  const rain = new THREE.LineSegments(geo, mat);
  rain.frustumCulled = false;
  return rain;
}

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
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(winPos, 3));
  geo.setAttribute("color", new THREE.Float32BufferAttribute(winCol, 3));
  g.add(new THREE.Points(geo, new THREE.PointsMaterial({ size: 0.34, vertexColors: true, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true })));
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

export async function createGarage(host: HTMLElement, opts: GarageOptions): Promise<Garage> {
  const reduced = opts.reduced;
  const forceLow = new URLSearchParams(location.search).get("fx") === "low";
  let lowPower = reduced || forceLow;
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(BG);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  host.appendChild(renderer.domElement);
  renderer.domElement.setAttribute("aria-hidden", "true");

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(BG, 0.021);
  const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 200);
  const narrow = () => host.clientWidth / Math.max(1, host.clientHeight) < 0.9;
  const baseCam = () => (narrow() ? new THREE.Vector3(0.5, 1.2, 13.5) : new THREE.Vector3(0.4, 1.25, 8.2));
  camera.position.copy(baseCam());
  let lastCamY = 0; // vertical camera offset applied by the scroll choreography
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
    camera.position.y += lastCamY;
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

  // soft image-based light so metals are not pitch black (generated, no external HDR)
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.3;
  pmrem.dispose();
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
  let mirror: Reflector | null = null;
  const floorDim = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), wetAsphalt()); // puddles let the mirror through
  floorDim.rotation.x = -Math.PI / 2; floorDim.position.y = 0.002;
  const dryFloor = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), new THREE.MeshStandardMaterial({ color: 0x0c0e12, roughness: 0.35, metalness: 0.6 }));
  dryFloor.rotation.x = -Math.PI / 2;
  const mirrorScale = Math.min(window.devicePixelRatio || 1, 2) * 0.5;
  const buildMirror = (): void => {
    mirror = new Reflector(new THREE.PlaneGeometry(240, 240), {
      color: 0x59606c, textureWidth: Math.max(256, Math.floor(host.clientWidth * mirrorScale)), textureHeight: Math.max(256, Math.floor(host.clientHeight * mirrorScale)), clipBias: 0.003,
    });
    mirror.rotation.x = -Math.PI / 2;
    scene.add(mirror, floorDim);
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
  };
  resize();
  const ro = new ResizeObserver(() => { resize(); requestRender(); });
  ro.observe(host);

  // scroll-driven camera: side profile -> low 3/4 front
  let scrollP = 0;
  const applyScroll = (): void => {
    rig.rotation.y = -0.75 * scrollP;
    const wantY = -0.55 * scrollP;
    const dy = wantY - lastCamY; lastCamY = wantY;
    camera.position.y += dy; controls.target.y += dy * 0.6;
  };

  let revFn: () => number = () => 0;
  let running = false, visible = true, raf = 0, last = performance.now();
  const t00 = performance.now();
  let frames = 0, acc = 0, watchStart = performance.now();
  let watching = !reduced && new URLSearchParams(location.search).get("fx") !== "high"; // ?fx=high skips the FPS watchdog (testing)

  const draw = (): void => {
    const t = (performance.now() - t00) / 1000;
    const rev = revFn();
    (rain.material as THREE.ShaderMaterial).uniforms.uTime.value = t;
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
    renderer.render(scene, camera);
  };

  const loop = (now: number): void => {
    raf = requestAnimationFrame(loop);
    const dt = now - last; last = now;
    draw();
    if (watching && now - watchStart > 700) {
      frames++; acc += dt;
      if (acc >= 2000) {
        const fps = (frames * 1000) / acc;
        watching = false;
        if (fps < 40) { setLowPower(); opts.onLowPower(); }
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
    if (mirror) { scene.remove(mirror); mirror.getRenderTarget().dispose(); mirror = null; }
    scene.add(dryFloor);
    controls.autoRotate = false; controls.enableDamping = false;
    requestRender();
  }

  if (lowPower) requestRender(); else start();
  // keep static frame correct after glb swap / scroll
  const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) { start(); requestRender(); } else stop(); }, { threshold: 0 });
  io.observe(host);

  return {
    setScroll(p) { scrollP = Math.max(0, Math.min(1, p)); requestRender(); },
    setRevSource(fn) { revFn = fn; },
    setLowPower,
    setVisible(v) { visible = v; v ? start() : stop(); },
    render: requestRender,
    setCar,
    usingModel: () => modelLoaded,
    dispose() { stop(); ro.disconnect(); io.disconnect(); controls.dispose(); renderer.dispose(); renderer.domElement.remove(); },
  };
}
