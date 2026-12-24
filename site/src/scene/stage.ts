/* The hero scene: the test car on a wet pit lane at night. Real-time, physically based
   materials, reflections on the wet asphalt, rain and a little bloom on the lights. */
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { Reflector } from "three/addons/objects/Reflector.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { buildCar } from "./car";

export type Stage = { start(): void; stop(): void; dispose(): void; renderOnce(): void };

function noiseTexture(size: number, draw: (ctx: CanvasRenderingContext2D) => void): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = c.height = size;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

/** Asphalt: grain plus darker wet patches (puddles show more reflection). */
function asphalt(): { map: THREE.CanvasTexture; alpha: THREE.CanvasTexture } {
  const rnd = mulberry(7);
  const map = noiseTexture(512, (ctx) => {
    ctx.fillStyle = "#1a1c1f"; ctx.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 26000; i++) {
      const v = 20 + rnd() * 40;
      ctx.fillStyle = `rgb(${v},${v},${v + 3})`;
      ctx.fillRect(rnd() * 512, rnd() * 512, 1 + rnd() * 1.5, 1 + rnd() * 1.5);
    }
  });
  map.colorSpace = THREE.SRGBColorSpace;
  map.repeat.set(8, 8);
  const alpha = noiseTexture(512, (ctx) => {
    ctx.fillStyle = "#c8c8c8"; ctx.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 60; i++) {           // puddles: low alpha = more mirror shows through
      const x = rnd() * 512, y = rnd() * 512, r = 20 + rnd() * 70;
      const g = ctx.createRadialGradient(x, y, 0, x, y, r);
      g.addColorStop(0, "rgba(40,40,40,0.9)"); g.addColorStop(1, "rgba(40,40,40,0)");
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
    }
  });
  alpha.repeat.set(2, 2);
  return { map, alpha };
}

function mulberry(seed: number): () => number {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function contactShadow(): THREE.Mesh {
  const tex = noiseTexture(256, (ctx) => {
    const g = ctx.createRadialGradient(128, 128, 10, 128, 128, 128);
    g.addColorStop(0, "rgba(0,0,0,0.85)"); g.addColorStop(0.6, "rgba(0,0,0,0.35)"); g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = g; ctx.fillRect(0, 0, 256, 256);
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(6.6, 2.6),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }));
  m.rotation.x = -Math.PI / 2;
  m.position.y = 0.004;
  return m;
}

export function createStage(canvas: HTMLCanvasElement, opts: { motion: boolean }): Stage {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: "high-performance" });
  // Quality ladder: start at up to 1.5x pixels; drop a step whenever frames run slow (see tick).
  const ladder = [1.5, 1.25, 1, 0.8, 0.65].filter((r) => r <= Math.max(window.devicePixelRatio, 1));
  let step = 0;
  renderer.setPixelRatio(ladder[0] ?? 1);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;   // the car never moves: render its shadow once
  renderer.shadowMap.needsUpdate = true;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#0c0e11");
  scene.fog = new THREE.FogExp2("#0c0e11", 0.018);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.6;

  const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 120);
  const target = new THREE.Vector3(0.1, 0.42, 0);

  // lights: warm sodium key from the garage side, cold floodlight rim from behind
  scene.add(new THREE.HemisphereLight("#7d8aa0", "#0a0b0d", 0.25));
  const key = new THREE.SpotLight("#ffbf75", 95, 30, 0.42, 0.75, 1.6);
  key.position.set(1.5, 7.5, 5.5);
  key.target.position.copy(target);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.bias = -0.0004;
  scene.add(key, key.target);
  const rim = new THREE.SpotLight("#a9c8ff", 140, 40, 0.45, 0.8, 1.6);
  rim.position.set(-7, 5, -4.5);
  rim.target.position.copy(target);
  scene.add(rim, rim.target);
  const fill = new THREE.PointLight("#c9b2ff", 6, 8, 2);
  fill.position.set(2.5, 1.2, -3);
  scene.add(fill);

  // pit-lane light bars in the distance (they bloom and reflect in the puddles)
  const barMat = new THREE.MeshBasicMaterial({ color: new THREE.Color("#ffe3b0").multiplyScalar(6) });
  for (let i = 0; i < 9; i++) {
    const bar = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.05, 0.05), barMat);
    bar.position.set(-14 + i * 3.4, 4.2, -9);
    scene.add(bar);
  }
  // the garages behind: dim lit doorways, a pit wall in front of them
  const doorMat = new THREE.MeshBasicMaterial({ color: new THREE.Color("#171b22") });
  for (let i = 0; i < 8; i++) {
    const door = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 3.4), doorMat);
    door.position.set(-24 + i * 6.4, 1.7, -22);
    scene.add(door);
  }
  const wall = new THREE.Mesh(new THREE.BoxGeometry(60, 1, 0.3), new THREE.MeshStandardMaterial({ color: "#14171b", roughness: 0.85 }));
  wall.position.set(0, 0.5, -9);
  scene.add(wall);
  const coolMat = new THREE.MeshBasicMaterial({ color: new THREE.Color("#8fb4ff").multiplyScalar(4) });
  for (let i = 0; i < 6; i++) {
    const post = new THREE.Mesh(new THREE.BoxGeometry(0.04, 2.6, 0.04), coolMat);
    post.position.set(-12 + i * 5, 1.3, 7.5);
    scene.add(post);
  }

  // wet ground: a mirror under a partly transparent asphalt layer
  const mirror = new Reflector(new THREE.PlaneGeometry(80, 80), {
    textureWidth: 512, textureHeight: 512, color: new THREE.Color("#5c6066"),
  });
  mirror.rotation.x = -Math.PI / 2;
  scene.add(mirror);
  const { map, alpha } = asphalt();
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshStandardMaterial({
    map, alphaMap: alpha, transparent: true, roughness: 0.66, metalness: 0.05, color: "#9a9a9a",
  }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = 0.002;
  ground.receiveShadow = true;
  scene.add(ground, contactShadow());

  const { group: car, rainLight } = buildCar();
  car.rotation.y = 0.0;
  scene.add(car);

  // rain: thin streaks animated on the GPU (the CPU never touches them after setup)
  const drops = opts.motion ? 1800 : 0;
  const rnd = mulberry(3);
  const rainPos = new Float32Array(drops * 6);
  const rainTip = new Float32Array(drops * 2);
  for (let i = 0; i < drops; i++) {
    const x = (rnd() - 0.5) * 18, y = rnd() * 8, z = (rnd() - 0.5) * 14;
    rainPos.set([x, y, z, x - 0.02, y, z], i * 6);
    rainTip.set([0, 1], i * 2);
  }
  const rainGeo = new THREE.BufferGeometry();
  rainGeo.setAttribute("position", new THREE.BufferAttribute(rainPos, 3));
  rainGeo.setAttribute("tip", new THREE.BufferAttribute(rainTip, 1));
  const rainUniforms = { uTime: { value: 0 } };
  const rain = new THREE.LineSegments(rainGeo, new THREE.ShaderMaterial({
    uniforms: rainUniforms, transparent: true, depthWrite: false,
    vertexShader: `attribute float tip; uniform float uTime;
      void main() {
        vec3 p = position;
        p.y = mod(p.y - uTime * 9.0, 8.0) - tip * 0.28;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: `void main() { gl_FragColor = vec4(0.79, 0.84, 0.91, 0.26); }`,
  }));
  rain.frustumCulled = false;
  if (drops) scene.add(rain);

  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.32, 0.45, 0.95);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());

  // camera: slow orbit; drag to turn the car around
  let yaw = 0.62, pitch = 0.1, dist = 12, spin = opts.motion ? 0.035 : 0;
  let dragging = false, lastX = 0, lastY = 0, idleAt = 0;
  const onDown = (e: PointerEvent) => { dragging = true; lastX = e.clientX; lastY = e.clientY; canvas.setPointerCapture(e.pointerId); };
  const onMove = (e: PointerEvent) => {
    if (!dragging) return;
    yaw -= (e.clientX - lastX) * 0.006;
    pitch = THREE.MathUtils.clamp(pitch + (e.clientY - lastY) * 0.003, 0.03, 0.55);
    lastX = e.clientX; lastY = e.clientY; idleAt = performance.now();
    if (!opts.motion) renderOnce();
  };
  const onUp = () => { dragging = false; };
  canvas.addEventListener("pointerdown", onDown);
  canvas.addEventListener("pointermove", onMove);
  canvas.addEventListener("pointerup", onUp);
  canvas.addEventListener("pointercancel", onUp);

  const resize = () => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    composer.setSize(w, h);
    bloom.setSize(w, h);
    camera.aspect = w / h;
    const wide = w / h >= 1;
    dist = wide ? 12 : 15;                  // phones: step back so the whole car fits
    // desktop: push the car to the right, away from the tower and the headline
    if (wide) camera.setViewOffset(w, h, -w * 0.15, h * 0.05, w, h); else camera.clearViewOffset();
    camera.updateProjectionMatrix();
  };
  const ro = new ResizeObserver(() => { resize(); if (!running) renderOnce(); });
  ro.observe(canvas);

  const place = () => {
    camera.position.set(target.x + dist * Math.cos(pitch) * Math.cos(yaw), target.y + dist * Math.sin(pitch) + 0.35,
      target.z + dist * Math.cos(pitch) * Math.sin(yaw));
    camera.lookAt(target);
  };
  const renderOnce = () => { place(); composer.render(); };

  let running = false, raf = 0, last = performance.now(), frames = 0, windowStart = 0, warm = 0;
  const FRAME = 1000 / 60;                   // cap at 60 fps: 120 Hz screens would double the work
  const tick = (now: number) => {
    if (running) raf = requestAnimationFrame(tick);
    const elapsed = now - last;
    if (elapsed < FRAME - 1) return;
    const dt = Math.min(elapsed / 1000, 0.05);
    last = now;
    if (!dragging && now - idleAt > 2500) yaw += spin * dt;
    rainUniforms.uTime.value = now / 1000;
    (rainLight.material as THREE.MeshStandardMaterial).emissiveIntensity = Math.sin(now / 160) > 0 ? 5 : 0.3;
    renderOnce();
    // adaptive quality: measured over each second of running (after a 1 s warm-up for shader
    // compilation); under 45 fps drops one step of resolution, the last step also drops bloom
    if (!windowStart) { windowStart = now; return; }
    frames++;
    if (now - windowStart >= 1000) {
      const fps = (frames * 1000) / (now - windowStart);
      if (warm++ > 0 && fps < 45 && step < ladder.length - 1) {
        step++;
        renderer.setPixelRatio(ladder[step]);
        composer.setPixelRatio(ladder[step]);
        resize();
        if (step === ladder.length - 1) bloom.enabled = false;
      }
      frames = 0; windowStart = now;
    }
  };

  resize();
  return {
    start() { if (running) return; if (!opts.motion) { renderOnce(); setTimeout(renderOnce, 400); return; } running = true; last = performance.now() - FRAME; windowStart = 0; frames = 0; raf = requestAnimationFrame(tick); },
    stop() { running = false; cancelAnimationFrame(raf); },
    renderOnce,
    dispose() {
      running = false; cancelAnimationFrame(raf); ro.disconnect();
      canvas.removeEventListener("pointerdown", onDown);
      renderer.dispose(); pmrem.dispose(); composer.dispose();
    },
  };
}
