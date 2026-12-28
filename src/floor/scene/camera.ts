// SPDX-License-Identifier: AGPL-3.0-only
// The camera: the player drags it round, and the game glides it to a view.
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { CARRIED_KEY, LOOKED_KEY } from "./constants.ts";
import { place } from "./maths.ts";
import type { Stage } from "./stage.ts";

/** The view of the warehouse corner: the stock bays in front of the racking. */
const WAREHOUSE = { position: new THREE.Vector3(-6.9, 16.6, 4.6), target: new THREE.Vector3(-8.3, 0.2, -4.1) };
const HOME = { position: new THREE.Vector3(23.1, 23.1, 27.5), target: new THREE.Vector3(0, 0.5, 0.5) };

export class CameraRig {
  readonly controls: OrbitControls;
  flight: { position: THREE.Vector3; target: THREE.Vector3 } | null = null;

  constructor(private stage: Stage) {
    const host = stage.host;
    // The camera starts high and far, then glides down to the floor.
    this.stage.camera.position.set(48, 62, 66);
    this.controls = new OrbitControls(this.stage.camera, this.stage.renderer.domElement);
    this.controls.target.copy(HOME.target);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.rotateSpeed = 0.55;
    this.controls.zoomSpeed = 0.8;
    // Close enough to read a face or a derailleur: the models are built to be looked at.
    this.controls.minDistance = 1.6;
    this.controls.maxDistance = 85;
    this.controls.minPolarAngle = 0.12;
    this.controls.maxPolarAngle = 1.44;
    this.controls.zoomToCursor = true;
    this.controls.addEventListener("start", () => {
      this.flight = null;
      host.dataset.moved = "true";
      // The hint has done its work once; it does not come back on the next visit.
      try {
        localStorage.setItem(LOOKED_KEY, "1");
      } catch {
        // A blocked store only means the hint shows again.
      }
    });
    try {
      if (localStorage.getItem(LOOKED_KEY)) host.dataset.moved = "true";
      if (localStorage.getItem(CARRIED_KEY)) host.dataset.carried = "true";
    } catch {
      // As above.
    }
    this.flight = { position: HOME.position.clone(), target: HOME.target.clone() };
    // In development the camera can be placed by hand, to look at the scene from every side.
    if (import.meta.env.DEV) {
      (window as unknown as Record<string, unknown>).lookFrom = (
        turn: number,
        tilt: number,
        far: number,
        x = 0,
        y = 0,
        up = 0.8
      ) => {
        const target = place(x, y, up);
        const flat = Math.cos(tilt) * far;
        this.flight = {
          position: target
            .clone()
            .add(new THREE.Vector3(Math.sin(turn) * flat, Math.sin(tilt) * far, Math.cos(turn) * flat)),
          target
        };
      };
    }
  }

  /** Glides the camera back to the view of the whole floor. */
  home() {
    this.flight = { position: HOME.position.clone(), target: HOME.target.clone() };
  }

  /** Glides the camera to the warehouse corner, where the stock stands. */
  warehouse() {
    this.flight = { position: WAREHOUSE.position.clone(), target: WAREHOUSE.target.clone() };
  }

  /** Glides the camera to look at one station or spot. */
  focus(stationId: string) {
    const at = this.stage.spotOf(stationId);
    if (!at) return;
    const target = place(at[0], at[1], 1);
    this.flight = { target, position: target.clone().add(new THREE.Vector3(7.5, 7, 9.5)) };
  }

  /** Flies and turns the camera for one frame, and keeps it over the floor. */
  update(dt: number) {
    this.fly(dt);
    // From far out a low camera would sit inside the trees, so it stays higher the further it is.
    const out = THREE.MathUtils.clamp((this.stage.camera.position.distanceTo(this.controls.target) - 22) / 38, 0, 1);
    this.controls.maxPolarAngle = 1.44 - 0.42 * out;
    this.controls.update();
    // Keep the floor in reach however far the camera is dragged.
    this.controls.target.x = THREE.MathUtils.clamp(this.controls.target.x, -16, 16);
    this.controls.target.z = THREE.MathUtils.clamp(this.controls.target.z, -12, 12);
    this.controls.target.y = THREE.MathUtils.clamp(this.controls.target.y, 0, 6);
  }

  private fly(dt: number) {
    if (!this.flight) return;
    const k = 1 - Math.exp(-2.6 * dt);
    this.stage.camera.position.lerp(this.flight.position, k);
    this.controls.target.lerp(this.flight.target, k);
    if (this.stage.camera.position.distanceTo(this.flight.position) < 0.02) this.flight = null;
  }
}
