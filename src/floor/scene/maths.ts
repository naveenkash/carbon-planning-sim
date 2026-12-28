// SPDX-License-Identifier: AGPL-3.0-only
// The small sums every part of the scene shares.
import * as THREE from "three";

/** Moves `from` toward `to`, covering the same share of the gap per second at any frame rate. */
export const damp = (from: number, to: number, rate: number, dt: number) =>
  from + (to - from) * (1 - Math.exp(-rate * dt));

export const dampAngle = (from: number, to: number, rate: number, dt: number) => {
  const turn = ((((to - from) % (Math.PI * 2)) + Math.PI * 3) % (Math.PI * 2)) - Math.PI;
  return from + turn * (1 - Math.exp(-rate * dt));
};

/** Floor metres to scene space: the floor's y axis runs into the screen. */
export const place = (x: number, y: number, height = 0) => new THREE.Vector3(x, height, -y);
