// SPDX-License-Identifier: AGPL-3.0-only
// What each part of the scene keeps about the things it draws.
import type * as THREE from "three";
import type { StationState } from "../playback.ts";

export type Wall = { node: THREE.Object3D; normal: THREE.Vector3; at: THREE.Vector3; up: number };
export type Door = { node: THREE.Object3D; wall: Wall; at: THREE.Vector3; open: number };
export type Station = {
  /** The model of each state. Only the idle one is sure to be there: the others load after the floor is shown. */
  variants: Partial<Record<StationState, THREE.Object3D>>;
  /** The model on show now: the state's own, or the idle one until that has loaded. */
  shown: THREE.Object3D;
  spinners: { node: THREE.Object3D; axis: "x" | "z" }[];
  speed: number;
  angle: number;
  work: THREE.Vector3;
  heat: number;
  smoke: number;
  state: StationState;
};
/** One person of the crew. The same figure stands, walks and is carried, so who is who never changes. */
export type Figure = {
  name: string;
  node: THREE.Object3D;
  shown: number;
  /** The station they stand at, and which of its spots. Null while they are off the floor. */
  place: string | null;
  slot: number;
};
export type Mover = {
  node: THREE.Object3D;
  /** Whoever pushes the cart; seen only while it moves. */
  pusher: THREE.Object3D | null;
  moving: number;
  goal: THREE.Vector3;
  heading: number;
  size: number;
  fixedHeading: boolean;
  /** A move from one standing place to another, such as into a waiting spot: where it began, how far through it is (0 to 1), and the seconds it takes. */
  hop: { from: THREE.Vector3; done: number; seconds: number } | null;
  /** How far its place moved in the frame before, in metres. */
  lastStep: number;
};

export type Pad = {
  itemId: string;
  outline: THREE.Mesh;
  fill: THREE.Mesh;
  label: THREE.Mesh;
  text: HTMLCanvasElement;
  /** The quantity the stencil last wrote. */
  wrote: string;
  hit: THREE.Mesh;
  shown: number;
  glow: number;
  tint: THREE.Color;
};

/** Something the player picked up off the floor. */
export type Held = { type: "person"; place: string; who: string } | { type: "cart"; jobId: string };
/** What the pointer is on. */
export type Under =
  | { type: "station"; place: string }
  | { type: "cart"; jobId: string }
  | { type: "person"; place: string; who: string }
  | { type: "spare" };

export type Spray = {
  points: THREE.Points;
  positions: Float32Array;
  velocity: Float32Array;
  life: Float32Array;
  next: number;
  owed: number;
  rate: number;
  gravity: number;
  lifetime: number;
  launch: (velocity: THREE.Vector3) => void;
};

/** What is in the player's hand, and where a drop would put it. */
export type Carried = {
  what: Held;
  /** The figure carried for a person. A cart is its own mover. */
  node: THREE.Object3D | null;
  origin: THREE.Vector3;
  at: THREE.Vector3;
  under: Under | null;
  ok: boolean | null;
};
