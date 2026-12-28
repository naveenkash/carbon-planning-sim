// SPDX-License-Identifier: AGPL-3.0-only
// The crew: each person stands at their station, walks to another, and comes and goes.
import * as THREE from "three";
import type { Frame } from "../playback.ts";
import { damp, dampAngle, place } from "./maths.ts";
import type { Stage } from "./stage.ts";
import type { Stations } from "./stations.ts";
import type { Figure } from "./types.ts";

/** How fast a person walks across the floor, in metres a second. */
const WALK_PACE = 5.5;

/** Model files of the other people who can stand at a station. */
export const CREW_LOOKS = ["prop_worker-2", "prop_worker-3", "prop_worker-4"];

export class Figures {
  /** The people models the crew's figures are copied from. */
  people: THREE.Object3D[] = [];
  /** The crew by name, in a fixed order: it decides which model each person gets. */
  cast: string[] = [];
  figures = new Map<string, Figure>();
  /** True while a figure walks, grows or shrinks. */
  walking = false;

  constructor(
    private stage: Stage,
    private machines: Stations
  ) {}

  /** Keeps the people models the figures are copied from. */
  build(models: Record<string, THREE.Object3D>) {
    // The crew stand by their stations, on the side the carts come to, facing the machine.
    if (this.stage.props.worker)
      this.people = [
        this.stage.props.worker,
        ...CREW_LOOKS.map((name) => models[name]).filter((model) => model !== undefined)
      ];
  }

  /** The spot a person stands on at a station: its marked ones first, then further along the same side. */
  private standAt(id: string, slot: number): { at: THREE.Vector3; facing: number } | null {
    const spot = this.stage.layout.stations[id];
    if (!spot) return null;
    const marked = spot.crew ?? [];
    const use = marked[Math.min(slot, marked.length - 1)];
    if (!use) return { at: place(spot.in[0], spot.in[1]), facing: 0 };
    const extra = Math.max(0, slot - (marked.length - 1));
    const along = this.awayFromStation(use[0], use[1]);
    return { at: place(use[0] + extra * 0.75 * along, use[1] - extra * 0.35), facing: use[2] };
  }

  /**
   * Stands each person where the crew plan has them. A person given another station walks there,
   * and one who goes home or comes in shrinks or grows on the spot.
   */
  draw(frame: Frame, dt: number, snap: boolean, carried: THREE.Object3D | null) {
    if (this.people.length === 0) return;
    const want = new Map<string, { place: string; slot: number }>();
    for (const [id, station] of Object.entries(this.machines.stations)) {
      // The running model has its own operator; the others stand by.
      const names = (frame.who[id] ?? []).slice(station.state === "running" ? 1 : 0);
      // Whoever already stands here keeps their spot; a newcomer takes the first free one.
      const taken = new Set<number>();
      const later: string[] = [];
      for (const name of names) {
        const figure = this.figures.get(name);
        if (figure && figure.place === id && !taken.has(figure.slot) && figure.slot < Math.max(names.length, 2)) {
          taken.add(figure.slot);
          want.set(name, { place: id, slot: figure.slot });
        } else later.push(name);
      }
      for (const name of later) {
        let slot = 0;
        while (taken.has(slot)) slot++;
        taken.add(slot);
        want.set(name, { place: id, slot });
      }
    }
    for (const name of want.keys()) {
      if (this.figures.has(name)) continue;
      const look = Math.max(0, this.cast.indexOf(name));
      const node = this.people[look % this.people.length]!.clone(true);
      node.scale.setScalar(0.001);
      node.visible = false;
      this.stage.scene.add(node);
      this.figures.set(name, { name, node, shown: 0, place: null, slot: 0 });
    }
    this.walking = false;
    let index = 0;
    for (const figure of this.figures.values()) {
      index++;
      const to = want.get(figure.name) ?? null;
      const inHand = carried === figure.node;
      const stand = to ? this.standAt(to.place, to.slot) : null;
      figure.place = to?.place ?? null;
      if (to) figure.slot = to.slot;
      const goal = inHand || stand ? 1 : 0;
      figure.shown = snap ? goal : damp(figure.shown, goal, 6, dt);
      if (Math.abs(figure.shown - goal) > 0.01) this.walking = true;
      const node = figure.node;
      node.visible = figure.shown > 0.01;
      node.scale.setScalar(Math.max(0.001, figure.shown));
      if (inHand || !stand) continue;
      const gap = Math.hypot(stand.at.x - node.position.x, stand.at.z - node.position.z);
      if (snap || figure.shown < 0.05 || gap < 0.02) {
        // Coming in, or already there: stand on the spot, facing the machine.
        if (snap || figure.shown < 0.05) {
          node.position.copy(stand.at);
          node.rotation.set(0, stand.facing, 0);
        } else {
          node.rotation.y = dampAngle(node.rotation.y, stand.facing, 8, dt);
          node.rotation.z = damp(node.rotation.z, 0, 10, dt);
          node.position.y = Math.abs(Math.sin(this.stage.clock * 2.2 + index * 1.7)) * 0.02;
        }
        continue;
      }
      // Walking: a steady pace that eases off over the last steps, turned the way they go.
      this.walking = true;
      const step = Math.min(gap, Math.min(WALK_PACE, 0.6 + gap * 4) * dt);
      node.position.x += ((stand.at.x - node.position.x) / gap) * step;
      node.position.z += ((stand.at.z - node.position.z) / gap) * step;
      node.position.y =
        damp(node.position.y, 0, 9, dt) + Math.abs(Math.sin(this.stage.clock * 9)) * 0.03 * Math.min(1, gap);
      node.rotation.z = damp(node.rotation.z, 0, 10, dt);
      const heading =
        gap > 0.5 ? Math.atan2(-(stand.at.z - node.position.z), stand.at.x - node.position.x) : stand.facing;
      node.rotation.y = dampAngle(node.rotation.y, heading, 8, dt);
    }
  }

  /** Which way along x leads away from the nearest station: -1 or 1. */
  private awayFromStation(x: number, y: number): number {
    let nearest = Infinity;
    let side = 1;
    for (const spot of Object.values(this.stage.layout.stations)) {
      const distance = Math.hypot(spot.at[0] - x, spot.at[1] - y);
      if (distance < nearest) {
        nearest = distance;
        side = x < spot.at[0] ? -1 : 1;
      }
    }
    return side;
  }
}
