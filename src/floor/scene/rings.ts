// SPDX-License-Identifier: AGPL-3.0-only
// Rings that spread across the floor from where something just happened.
import * as THREE from "three";
import { place } from "./maths.ts";
import type { Stage } from "./stage.ts";

export class Rings {
  rings: { mesh: THREE.Mesh; age: number }[] = [];
  readonly ringShape = new THREE.RingGeometry(0.86, 1, 64);

  constructor(private stage: Stage) {}

  /** Sends rings out across the floor from a station or spot, to show that something happened there. */
  ping(where: string, tone: "good" | "bad" | "plain" = "plain") {
    const at = this.stage.spotOf(where);
    if (!at) return;
    const color = tone === "good" ? 0x4ade80 : tone === "bad" ? 0xff6b5e : 0xffb648;
    for (let i = 0; i < 3; i++) {
      const mesh = new THREE.Mesh(
        this.ringShape,
        new THREE.MeshBasicMaterial({
          color,
          transparent: true,
          opacity: 0,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          fog: false
        })
      );
      mesh.rotation.x = -Math.PI / 2;
      mesh.position.copy(place(at[0], at[1], 0.06 + i * 0.01));
      mesh.renderOrder = 5;
      this.stage.scene.add(mesh);
      this.rings.push({ mesh, age: -i * 0.28 });
    }
  }

  draw(dt: number) {
    this.rings = this.rings.filter((ring) => {
      ring.age += dt;
      const k = ring.age / 1.5;
      const material = ring.mesh.material as THREE.MeshBasicMaterial;
      if (k >= 1) {
        this.stage.scene.remove(ring.mesh);
        material.dispose();
        return false;
      }
      if (k > 0) {
        // It opens fast and slows as it fades, like a ripple.
        const open = 1 - (1 - k) ** 3;
        ring.mesh.scale.setScalar(0.5 + open * 3.4);
        material.opacity = 0.95 * (1 - k) ** 1.6;
      }
      return true;
    });
  }
}
