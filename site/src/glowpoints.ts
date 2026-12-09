import * as THREE from "three/webgpu";
import { color, float, instancedBufferAttribute } from "three/tsl";

/**
 * Additive glow points that keep their size under WebGPU (which only draws 1-px point
 * primitives): an instanced Sprite with a PointsNodeMaterial, one instance per point.
 * Size is in world units at the old PointsMaterial scale (size attenuation on).
 */
export function glowPoints(positions: number[], colors: number[] | null, size: number, tint = 0xffffff): THREE.Sprite {
  const pos = new THREE.InstancedBufferAttribute(new Float32Array(positions), 3);
  const mat = new THREE.PointsNodeMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true,
  });
  mat.positionNode = instancedBufferAttribute(pos);
  mat.sizeNode = float(size);
  // TSL node generics are too strict for a colour-or-attribute choice; both are vec3 at runtime
  mat.colorNode = (colors
    ? instancedBufferAttribute(new THREE.InstancedBufferAttribute(new Float32Array(colors), 3))
    : color(tint)) as unknown as typeof mat.colorNode;
  const sprite = new THREE.Sprite(mat);
  sprite.count = positions.length / 3;
  sprite.frustumCulled = false;
  return sprite;
}
