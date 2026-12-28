// SPDX-License-Identifier: AGPL-3.0-only
// The walls drop out of the camera's way, and the roller doors open for a truck.
import * as THREE from "three";
import type { Frame } from "../playback.ts";
import { damp, place } from "./maths.ts";
import type { Stage } from "./stage.ts";
import type { Door, Wall } from "./types.ts";

const DOOR_HEIGHT = 3.6;
/** How much of a wall is left standing when it drops out of the camera's way. */
const WALL_LOW = 0.1;

export class Walls {
  private walls: Wall[] = [];
  private doors: Door[] = [];

  constructor(private stage: Stage) {}

  /** Finds the walls and doors in the floor model. */
  build(floor: THREE.Object3D) {
    const wall = (name: string, normal: [number, number, number], at: [number, number, number]) => {
      const node = floor.getObjectByName(name);
      if (!node) return null;
      const made = { node, normal: new THREE.Vector3(...normal), at: new THREE.Vector3(...at), up: 1 };
      this.walls.push(made);
      return made;
    };
    const back = wall("wall_back", [0, 0, -1], [0, 0, -9.15]);
    wall("wall_front", [0, 0, 1], [0, 0, 9.15]);
    const left = wall("wall_left", [-1, 0, 0], [-13.15, 0, 0]);
    wall("wall_right", [1, 0, 0], [13.15, 0, 0]);
    const door = (name: string, on: Wall | null, spot: string) => {
      const node = floor.getObjectByName(name);
      const at = this.stage.layout.spots[spot];
      if (node && on && at) this.doors.push({ node, wall: on, at: place(at[0], at[1]), open: 0 });
    };
    door("door_ship", back, "ship");
    door("door_dock", left, "dock");
  }

  draw(frame: Frame, dt: number) {
    for (const wall of this.walls) {
      // A wall between the camera and the floor drops out of the way.
      const outside = this.stage.camera.position.clone().sub(wall.at).dot(wall.normal) > -1.5;
      wall.up = damp(wall.up, outside ? WALL_LOW : 1, 6, dt);
      wall.node.scale.y = wall.up;
    }
    for (const door of this.doors) {
      const near = frame.actors.some(
        (actor) => actor.prop === "truck" && place(actor.x, actor.y).distanceTo(door.at) < 17
      );
      door.open = damp(door.open, near ? 1 : 0, 3.5, dt);
      // It hangs from its top edge, which comes down with the wall.
      door.node.position.y = DOOR_HEIGHT * door.wall.up;
      door.node.scale.y = door.wall.up * (1 - 0.94 * door.open);
    }
  }
}
