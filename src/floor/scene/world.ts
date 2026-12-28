// SPDX-License-Identifier: AGPL-3.0-only
// Loading: the layout and the models the scene is built from.
import type * as THREE from "three";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { Layout, StationState } from "../playback.ts";
import { STATES } from "./constants.ts";
import { CREW_LOOKS } from "./figures.ts";

/** A station's models that load after the floor is shown: a new run starts with every station idle. */
export const LATE_STATES: StationState[] = STATES.filter((state) => state !== "idle");

/**
 * Where a model file is. The address carries the version of the whole set, so a browser may keep a model
 * for good: a changed set has a new address.
 */
export const modelUrl = (base: string, file: string) => `${base}${file}?v=${__MODELS__}`;

/** Loads the layout and the models the first picture needs. The loader comes back too, for what loads late. */
export async function loadModels(
  base: string,
  onProgress: (share: number) => void
): Promise<{ layout: Layout; models: Record<string, THREE.Object3D>; loader: GLTFLoader }> {
  const layout: Layout = await (await fetch(modelUrl(base, "layout.json"))).json();
  const names = [
    "floor",
    ...Object.keys(layout.stations).map((id) => `${id}_idle`),
    ...layout.props.map((prop) => `prop_${prop}`),
    // the worker with hands on a cart's bar
    "prop_worker-push",
    // more people, so a station's crew is not one person copied
    ...CREW_LOOKS
  ];
  // The models are stored compressed (scripts/compress-models.mjs); the loader unpacks them with this decoder.
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  let done = 0;
  const models = await Promise.all(
    names.map(async (name) => {
      const gltf = await loader.loadAsync(modelUrl(base, `${name}.glb`));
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
