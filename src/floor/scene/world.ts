// SPDX-License-Identifier: AGPL-3.0-only
// Loading: the layout and every model the scene is built from.
import type * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { Layout } from "../playback.ts";
import { STATES } from "./constants.ts";
import { CREW_LOOKS } from "./figures.ts";

/** Loads the layout and every model. The loader comes back too, for what may load late. */
export async function loadModels(
  base: string,
  onProgress: (share: number) => void
): Promise<{ layout: Layout; models: Record<string, THREE.Object3D>; loader: GLTFLoader }> {
  const layout: Layout = await (await fetch(`${base}layout.json`)).json();
  const names = [
    "floor",
    ...Object.keys(layout.stations).flatMap((id) => STATES.map((state) => `${id}_${state}`)),
    ...layout.props.map((prop) => `prop_${prop}`),
    // the worker with hands on a cart's bar
    "prop_worker-push",
    // more people, so a station's crew is not one person copied
    ...CREW_LOOKS
  ];
  const loader = new GLTFLoader();
  let done = 0;
  const models = await Promise.all(
    names.map(async (name) => {
      const gltf = await loader.loadAsync(`${base}${name}.glb`);
      onProgress(++done / names.length);
      return [name, gltf.scene] as const;
    })
  );
  return { layout, models: Object.fromEntries(models), loader };
}

/** Every solid thing casts a shadow, and everything takes one. */
export function castShadows(models: Record<string, THREE.Object3D>) {
  for (const model of Object.values(models)) {
    model.traverse((node) => {
      const mesh = node as THREE.Mesh;
      if (!mesh.isMesh) return;
      const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      const solid = materials.every((material) => !material.transparent);
      mesh.castShadow = solid;
      mesh.receiveShadow = true;
    });
  }
}
