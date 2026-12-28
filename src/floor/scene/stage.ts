// SPDX-License-Identifier: AGPL-3.0-only
// What every part of the scene draws on: the renderer, the camera, the layout and the pointer.
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import type { Layout } from "../playback.ts";
import { STATION_REACH } from "./constants.ts";

/** How far up the window the picture is moved, as a share of its height. */
const LIFT_SHARE = 0.075;

export class Stage {
  readonly renderer: THREE.WebGLRenderer;
  readonly composer: EffectComposer;
  readonly bloom: UnrealBloomPass;
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(32, 1, 0.2, 400);
  disposed = false;
  props: Record<string, THREE.Object3D> = {};
  pointer: { x: number; y: number; downAt: [number, number] | null } | null = null;
  clock = 0;
  private frames = 0;
  private spent = 0;
  private observer: ResizeObserver;

  constructor(
    readonly host: HTMLElement,
    readonly overlay: HTMLElement,
    readonly layout: Layout
  ) {
    this.renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.toneMapping = THREE.NeutralToneMapping;
    this.renderer.toneMappingExposure = 0.9;
    host.prepend(this.renderer.domElement);

    const target = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 });
    this.composer = new EffectComposer(this.renderer, target);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.28, 0.55, 2.4);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());

    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    pmrem.dispose();

    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(host);
    this.resize();
  }

  resize() {
    const width = Math.max(1, this.host.clientWidth);
    const height = Math.max(1, this.host.clientHeight);
    this.renderer.setSize(width, height);
    this.composer.setPixelRatio(this.renderer.getPixelRatio());
    this.composer.setSize(width, height);
    this.camera.aspect = width / height;
    // A tall window needs a wider lens to keep the whole floor in view.
    this.camera.fov = width / height < 1.2 ? 44 : 32;
    // The page's bottom panel covers the lowest part of the window, so the picture sits higher than centre:
    // the floor's near corner and its spare bay stay in view above the panel.
    const lift = Math.round(height * LIFT_SHARE);
    this.camera.setViewOffset(width, height, 0, lift, width, height);
    this.camera.updateProjectionMatrix();
  }

  /** Draws fewer pixels on a machine that cannot keep the picture smooth at full sharpness. */
  keepPace(dt: number) {
    this.frames += 1;
    this.spent += dt;
    if (this.frames < 90) return;
    const perFrame = this.spent / this.frames;
    this.frames = 0;
    this.spent = 0;
    const ratio = this.renderer.getPixelRatio();
    if (perFrame > 1 / 40 && ratio > 1) {
      this.renderer.setPixelRatio(Math.max(1, ratio - 0.25));
      this.resize();
    }
  }

  /** The line from the eye through the pointer. */
  aim(): THREE.Ray | null {
    if (!this.pointer) return null;
    const ray = new THREE.Raycaster();
    ray.setFromCamera(
      new THREE.Vector2(
        (this.pointer.x / this.host.clientWidth) * 2 - 1,
        -(this.pointer.y / this.host.clientHeight) * 2 + 1
      ),
      this.camera
    );
    return ray.ray;
  }

  /** Where the pointer touches the floor. */
  ground(ray: THREE.Ray): THREE.Vector3 | null {
    return ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3());
  }

  /** Where a station or a named spot is, in floor metres. */
  spotOf(where: string): [number, number] | null {
    return this.layout.stations[where]?.at ?? this.layout.spots[where] ?? null;
  }

  /** The station drawn at a point of the picture, in the picture's own pixels: the nearest one within reach, as the pointer finds it. */
  stationAt(x: number, y: number): string | null {
    const ray = new THREE.Raycaster();
    ray.setFromCamera(
      new THREE.Vector2((x / this.host.clientWidth) * 2 - 1, -(y / this.host.clientHeight) * 2 + 1),
      this.camera
    );
    const floor = this.ground(ray.ray);
    if (!floor) return null;
    let near: { place: string; far: number } | null = null;
    for (const [id, spot] of Object.entries(this.layout.stations)) {
      const far = Math.hypot(floor.x - spot.at[0], -floor.z - spot.at[1]);
      if (far < STATION_REACH && (!near || far < near.far)) near = { place: id, far };
    }
    return (near as { place: string } | null)?.place ?? null;
  }

  project(at: THREE.Vector3): { x: number; y: number; shown: boolean } {
    const point = at.clone().project(this.camera);
    return {
      x: (point.x * 0.5 + 0.5) * this.host.clientWidth,
      y: (-point.y * 0.5 + 0.5) * this.host.clientHeight,
      shown: point.z < 1 && Math.abs(point.x) < 1.3 && Math.abs(point.y) < 1.3
    };
  }

  /** Frees everything the scene made. The parts free their own textures and shapes first. */
  dispose() {
    this.observer.disconnect();
    this.scene.traverse((node) => {
      const mesh = node as THREE.Mesh;
      if (!mesh.isMesh && !(node as THREE.Points).isPoints) return;
      mesh.geometry.dispose();
      for (const material of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) material.dispose();
    });
    this.composer.dispose();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }
}
