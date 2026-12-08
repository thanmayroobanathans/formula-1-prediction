import * as THREE from "three";

/** Placeholder 1984 turbo-era car from primitives: no halo, exposed helmet, flat floor, tall rear wing. */
export interface CarParts { group: THREE.Group; exhaust: THREE.Mesh; }

export function buildPlaceholderCar(): CarParts {
  const g = new THREE.Group();
  const body = new THREE.MeshStandardMaterial({ color: 0x232831, metalness: 0.5, roughness: 0.38 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x0b0c10, metalness: 0.3, roughness: 0.7 });
  const rubber = new THREE.MeshStandardMaterial({ color: 0x08090b, metalness: 0, roughness: 0.9 });
  const ember = new THREE.MeshStandardMaterial({ color: 0x2a0d03, emissive: 0xff5a1f, emissiveIntensity: 1.4 });
  const amber = new THREE.MeshStandardMaterial({ color: 0x2a1c04, emissive: 0xf5a524, emissiveIntensity: 1.1 });
  const helmetMat = new THREE.MeshStandardMaterial({ color: 0xcfd2d8, metalness: 0.2, roughness: 0.35 });

  const add = (geo: THREE.BufferGeometry, mat: THREE.Material, x: number, y: number, z: number): THREE.Mesh => {
    const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m;
  };

  // monocoque + nose cone (front is +x)
  add(new THREE.BoxGeometry(2.3, 0.4, 0.56), body, -0.1, 0.46, 0);
  const nose = add(new THREE.CylinderGeometry(0.1, 0.24, 1.5, 20), body, 1.7, 0.36, 0);
  nose.rotation.z = Math.PI / 2;
  // flat floor (ground-effect era)
  add(new THREE.BoxGeometry(3.5, 0.05, 1.45), dark, -0.1, 0.17, 0);
  // slim sidepods
  for (const s of [-1, 1]) add(new THREE.BoxGeometry(1.5, 0.3, 0.3), body, -0.35, 0.4, s * 0.46);
  // engine cover, turbo-era airbox behind the driver, exhaust
  add(new THREE.BoxGeometry(1.2, 0.34, 0.42), body, -1.25, 0.52, 0);
  add(new THREE.BoxGeometry(0.34, 0.3, 0.3), body, -0.55, 0.86, 0);
  const exhaust = add(new THREE.CylinderGeometry(0.07, 0.09, 0.3, 16), ember, -2.0, 0.5, 0);
  exhaust.rotation.z = Math.PI / 2;
  // exposed driver: helmet + roll hoop, no halo
  add(new THREE.SphereGeometry(0.17, 24, 16), helmetMat, -0.05, 0.84, 0);
  add(new THREE.TorusGeometry(0.2, 0.025, 8, 20), dark, -0.35, 0.86, 0).rotation.y = Math.PI / 2;
  // front wing
  add(new THREE.BoxGeometry(0.42, 0.04, 1.75), body, 2.5, 0.2, 0);
  for (const s of [-1, 1]) add(new THREE.BoxGeometry(0.5, 0.2, 0.03), body, 2.5, 0.27, s * 0.88);
  // tall rear wing: two planes, endplates, uprights
  add(new THREE.BoxGeometry(0.5, 0.04, 1.2), body, -2.15, 1.18, 0);
  add(new THREE.BoxGeometry(0.4, 0.04, 1.2), body, -2.05, 1.0, 0);
  for (const s of [-1, 1]) {
    add(new THREE.BoxGeometry(0.7, 0.5, 0.03), body, -2.1, 1.1, s * 0.6);
    add(new THREE.BoxGeometry(0.05, 0.6, 0.05), dark, -1.95, 0.75, s * 0.32);
  }
  // accent stripes (generic ember line, no livery)
  for (const s of [-1, 1]) {
    add(new THREE.BoxGeometry(2.2, 0.018, 0.012), ember, -0.2, 0.52, s * 0.285);
    add(new THREE.BoxGeometry(2.4, 0.015, 0.012), amber, -0.2, 0.3, s * 0.62);
  }
  // wheels
  const wheel = (x: number, z: number, r: number, w: number): void => {
    const tyre = add(new THREE.CylinderGeometry(r, r, w, 36), rubber, x, r, z); tyre.rotation.x = Math.PI / 2;
    const ring = add(new THREE.TorusGeometry(r * 0.62, 0.012, 8, 40), ember, x, r, z + Math.sign(z) * (w / 2 + 0.002));
    ring.rotation.y = 0;
    const hub = add(new THREE.CylinderGeometry(r * 0.35, r * 0.35, w + 0.01, 20), dark, x, r, z); hub.rotation.x = Math.PI / 2;
    add(new THREE.CylinderGeometry(0.018, 0.018, 0.5, 8), dark, x, r + 0.1, z * 0.62).rotation.x = Math.PI / 2;
  };
  for (const s of [-1, 1]) { wheel(1.55, s * 0.72, 0.33, 0.32); wheel(-1.5, s * 0.8, 0.39, 0.52); }

  g.traverse((o) => { o.castShadow = false; });
  return { group: g, exhaust };
}

const LOGO_RE = /logo|decal|sticker|sponsor|livery|brand|badge|text/i;

/** Remove every texture that looks like a logo/livery so no trademarks ship, then fit the car to ~4.6 m long. */
export function sanitiseModel(root: THREE.Object3D): void {
  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    if (LOGO_RE.test(mesh.name)) { mesh.visible = false; return; }
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const m of mats as THREE.MeshStandardMaterial[]) {
      const tex = m.map;
      if (tex && (LOGO_RE.test(m.name) || LOGO_RE.test(tex.name))) { m.map = null; m.needsUpdate = true; }
      if (m.alphaMap && LOGO_RE.test(m.name)) { m.alphaMap = null; }
    }
  });
  const box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3());
  const longest = Math.max(size.x, size.z) || 1;
  const k = 4.6 / longest;
  root.scale.multiplyScalar(k);
  box.setFromObject(root);
  const c = box.getCenter(new THREE.Vector3());
  root.position.x -= c.x; root.position.z -= c.z; root.position.y -= box.min.y;
  // the supplied model must have its nose along +x; rotate if it is longer on z
  if (size.z > size.x) root.rotation.y = -Math.PI / 2;
}
