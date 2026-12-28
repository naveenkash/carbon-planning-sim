// SPDX-License-Identifier: AGPL-3.0-only
// What moves across the floor: job carts, trucks, and the forklift with its load.
import * as THREE from "three";
import { FORK_REACH, FORKLIFT_PARK, type Frame } from "../playback.ts";
import { waitingSpot } from "../queues.ts";
import { damp, dampAngle, place } from "./maths.ts";
import type { Stage } from "./stage.ts";
import type { Carried, Mover } from "./types.ts";

/** How high the forks hold a load when lowered under it, and how much further they raise it, in metres. */
const FORK_REST = 0.04;
const FORK_LIFT = 0.42;
/** A cart sent to another standing place is rolled there: the jump in metres that counts as being sent, and the pace in metres a second. */
const HOP_FROM = 0.6;
const HOP_PACE = 1.9;

export class Movers {
  private pusher: THREE.Object3D | null = null;
  readonly movers = new Map<string, Mover>();
  forklift: { node: THREE.Object3D; goal: THREE.Vector3; heading: number; lift: number } | null = null;

  constructor(private stage: Stage) {}

  /** Keeps the worker who pushes a cart, and parks the forklift. */
  build(models: Record<string, THREE.Object3D>) {
    this.pusher = models["prop_worker-push"] ?? null;

    const forklift = this.stage.props.forklift;
    if (forklift) {
      const home = place(...FORKLIFT_PARK);
      forklift.position.copy(home);
      this.stage.scene.add(forklift);
      forklift.rotation.y = Math.PI / 2;
      this.forklift = { node: forklift, goal: home.clone(), heading: Math.PI / 2, lift: 0 };
    }
  }

  /**
   * The forklift goes where the frame puts it, and turns to face the way it is
   * driving. The frame moves it only to fetch a load and put it away, so it
   * stands still whenever the clock does.
   */
  drive(frame: Frame, dt: number, snap: boolean) {
    const truck = this.forklift;
    if (!truck) return;
    const at = frame.forklift ?? { x: FORKLIFT_PARK[0], y: FORKLIFT_PARK[1], heading: Math.PI / 2, lift: 0 };
    const goal = place(at.x, at.y);
    truck.goal.copy(goal);
    truck.heading = at.heading;
    if (snap) {
      truck.node.position.copy(goal);
      truck.node.rotation.y = truck.heading;
      truck.lift = at.lift;
      return;
    }
    truck.node.position.x = damp(truck.node.position.x, goal.x, 9, dt);
    truck.node.position.z = damp(truck.node.position.z, goal.z, 9, dt);
    truck.node.rotation.y = dampAngle(truck.node.rotation.y, truck.heading, 6, dt);
    truck.lift = damp(truck.lift, at.lift, 8, dt);
  }

  draw(frame: Frame, dt: number, snap: boolean, held: Carried | null) {
    const seen = new Set<string>();
    for (const actor of frame.actors) {
      const template = this.stage.props[actor.prop];
      if (!template) continue;
      seen.add(actor.key);
      const goal = place(actor.x, actor.y);
      // Work waiting at a station stands on that station's waiting spots, each clear of everything else.
      const ahead = actor.wait ?? 0;
      const spot = actor.queue !== undefined && ahead > 0 ? waitingSpot(actor.queue, ahead) : null;
      // With no spot left it waits out of sight, as it would in the stores.
      const room = ahead === 0 || spot !== null;
      if (spot) goal.copy(place(spot[0], spot[1]));
      else if (!room) goal.copy(this.movers.get(actor.key)?.goal ?? goal);
      // Standing still, it faces along its spot. At a station it faces east along the lane, whichever way the
      // work moves: a long bike turned the other way would reach across the next station's way out.
      const rest = spot ? spot[2] : actor.queue !== undefined && ahead === 0 ? 0 : null;
      // A load on the forks sits just ahead of the forklift, lifted off the floor, and turns with it.
      const fork = actor.carried ? this.forklift : null;
      const inHand = held?.what.type === "cart" && actor.key === `job:${held.what.jobId}`;
      if (inHand) goal.set(held!.at.x, 0, held!.at.z);
      if (fork) {
        const facing = fork.node.rotation.y;
        goal.set(
          fork.node.position.x + Math.cos(facing) * FORK_REACH,
          0,
          fork.node.position.z - Math.sin(facing) * FORK_REACH
        );
      }
      let mover = this.movers.get(actor.key);
      if (!mover) {
        const node = template.clone(true);
        node.position.copy(goal);
        node.scale.setScalar(0.001);
        node.rotation.y = actor.heading ?? rest ?? 0;
        this.stage.scene.add(node);
        let pusher: THREE.Object3D | null = null;
        if (actor.prop !== "truck" && this.pusher) {
          pusher = this.pusher.clone(true);
          pusher.position.set(-1.25, 0, 0);
          pusher.scale.setScalar(0.001);
          node.add(pusher);
        }
        mover = {
          node,
          pusher,
          moving: 0,
          goal,
          heading: actor.heading ?? rest ?? 0,
          size: 0,
          fixedHeading: actor.heading !== undefined,
          hop: null,
          lastStep: 0
        };
        this.movers.set(actor.key, mover);
      }
      // A cart turns to face the way its path is taking it.
      const step = goal.clone().sub(mover.goal);
      // Sent to another standing place (a waiting spot, or the station when its turn comes), it is rolled
      // there at a walk. That is a sudden move: along its path, one frame's step is much like the last one's,
      // however fast the clock runs.
      const stepped = Math.hypot(step.x, step.z);
      if (snap || fork || inHand) mover.hop = null;
      else if (!mover.hop && actor.queue !== undefined && stepped > HOP_FROM && stepped > 3 * mover.lastStep + 0.3)
        mover.hop = {
          from: mover.node.position.clone(),
          done: 0,
          seconds: Math.min(
            1.8,
            Math.max(0.7, Math.hypot(goal.x - mover.node.position.x, goal.z - mover.node.position.z) / HOP_PACE)
          )
        };
      if (fork) mover.heading = fork.node.rotation.y;
      // A truck is told which way it faces at every moment: it turns round on its way in.
      else if (actor.heading !== undefined) mover.heading = actor.heading;
      else if (rest !== null && !inHand && !mover.fixedHeading) {
        // On its way to where it stands it faces the way it goes, and squares up as it gets there.
        const toGo = goal.clone().sub(mover.node.position);
        // Rolled to another standing place it keeps the way it will stand, all the way: a cart's wheels swivel,
        // and a cart that turned on the spot by a station would swing its corner into what stands beside the lane.
        mover.heading = mover.hop || Math.hypot(toGo.x, toGo.z) < 0.5 ? rest : Math.atan2(-toGo.z, toGo.x);
      } else if (!mover.fixedHeading && step.lengthSq() > 1e-6) mover.heading = Math.atan2(-step.z, step.x);
      // On the forks it is as high as they are; the forks' own motion is already eased.
      mover.node.position.y = fork
        ? FORK_REST + FORK_LIFT * fork.lift
        : snap
          ? 0
          : damp(mover.node.position.y, inHand ? 0.32 : 0, 8, dt);
      if (mover.pusher) {
        // Someone walks the cart to where it is going, and steps away once it is there. Nobody walks a load the forklift has.
        const away = !fork && !inHand && mover.node.position.distanceTo(goal) > 0.12;
        mover.moving = damp(mover.moving, away ? 1 : 0, 6, dt);
        mover.pusher.scale.setScalar(Math.max(0.001, mover.moving));
        mover.pusher.position.y = Math.abs(Math.sin(this.stage.clock * 9)) * 0.045 * mover.moving;
      }
      mover.goal.copy(goal);
      mover.lastStep = stepped;
      if (snap) {
        mover.node.position.copy(goal);
        mover.node.rotation.y = mover.heading;
      } else if (mover.hop) {
        const hop = mover.hop;
        hop.done = Math.min(1, hop.done + dt / hop.seconds);
        // ease in and out
        const share = hop.done * hop.done * (3 - 2 * hop.done);
        mover.node.position.x = hop.from.x + (goal.x - hop.from.x) * share;
        mover.node.position.z = hop.from.z + (goal.z - hop.from.z) * share;
        mover.node.rotation.y = dampAngle(mover.node.rotation.y, mover.heading, 5, dt);
        if (hop.done >= 1) mover.hop = null;
      } else {
        mover.node.position.x = damp(mover.node.position.x, goal.x, 9, dt);
        mover.node.position.z = damp(mover.node.position.z, goal.z, 9, dt);
        mover.node.rotation.y = dampAngle(mover.node.rotation.y, mover.heading, 7, dt);
      }
      mover.size = damp(mover.size, room ? Math.min(1, actor.alpha * 1.4) : 0, 8, dt);
      mover.node.scale.setScalar(Math.max(0.001, mover.size));
    }
    for (const [key, mover] of this.movers) {
      if (seen.has(key)) continue;
      // Whatever leaves the picture shrinks away instead of vanishing.
      mover.size = snap ? 0 : damp(mover.size, 0, 10, dt);
      mover.node.scale.setScalar(Math.max(0.001, mover.size));
      if (mover.size < 0.02) {
        this.stage.scene.remove(mover.node);
        this.movers.delete(key);
      }
    }
  }
}
