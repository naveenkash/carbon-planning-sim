// SPDX-License-Identifier: AGPL-3.0-only
// The machines: which model of each is shown, what turns, and the sparks, paint and smoke.
import * as THREE from "three";
import type { Frame, StationState } from "../playback.ts";
import { STATES } from "./constants.ts";
import { damp, place } from "./maths.ts";
import type { Stage } from "./stage.ts";
import type { Spray, Station } from "./types.ts";

/** How far west and east of the spare bay's middle a second machine's way in and way out may be, in metres. */
const SECOND_LANE = [-1.7, 2.5] as const;

function softDot(): THREE.Texture {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 64;
  const context = canvas.getContext("2d")!;
  const gradient = context.createRadialGradient(32, 32, 0, 32, 32, 32);
  gradient.addColorStop(0, "rgba(255,255,255,1)");
  gradient.addColorStop(0.4, "rgba(255,255,255,0.55)");
  gradient.addColorStop(1, "rgba(255,255,255,0)");
  context.fillStyle = gradient;
  context.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(canvas);
}

export class Stations {
  stations: Record<string, Station> = {};
  sprays: { spray: Spray; station: string; when: "heat" | "smoke" }[] = [];
  /** The second machine in the spare bay, and any that is on its way out. */
  second: { base: string; wrap: THREE.Group; grown: number } | null = null;
  leaving: { base: string; wrap: THREE.Group; grown: number }[] = [];
  private arc = new THREE.PointLight(0x9fc4ff, 0, 9, 1.6);
  readonly dot = softDot();

  constructor(private stage: Stage) {
    this.stage.scene.add(this.arc);
  }

  /** Stands every station's idle model on the floor. */
  build(models: Record<string, THREE.Object3D>) {
    for (const [id, spot] of Object.entries(this.stage.layout.stations)) {
      const idle = models[`${id}_idle`]!;
      const work = place(spot.work[0], spot.work[1], spot.work[2]);
      const station: Station = {
        variants: {},
        shown: idle,
        spinners: [],
        speed: 0,
        angle: 0,
        work,
        heat: 0,
        smoke: 0,
        state: "idle"
      };
      this.stations[id] = station;
      this.stand(station, "idle", idle, idle, this.stage.scene);
      this.addSprays(id, work);
    }
  }

  /** Stands a station's running or broken-down model, which loads after the floor is shown. */
  addVariant(id: string, state: StationState, model: THREE.Object3D) {
    const station = this.stations[id];
    if (!station || station.variants[state]) return;
    this.stand(station, state, model, model, this.stage.scene);
    // A second machine standing in the spare bay is this station's model again, so it gets its copy too.
    const copy = this.second?.base === id ? this.stations[`${id}-2`] : undefined;
    if (copy && this.second) this.standCopy(copy, state, model, id, this.second.wrap);
  }

  /** Puts one state's model under a parent, hidden unless it is the state on show, and finds what turns in it. */
  private stand(
    station: Station,
    state: StationState,
    model: THREE.Object3D,
    holder: THREE.Object3D,
    parent: THREE.Object3D
  ) {
    model.traverse((node) => {
      // Only the pivot turns. The mesh hanging from it shares its name's start and sits metres
      // off its own origin, so turning it too would swing the part out across the floor.
      if (!node.children.some((child) => child.name === `${node.name}_mesh`)) return;
      if (node.name.startsWith("spinX")) station.spinners.push({ node, axis: "x" });
      if (node.name.startsWith("spinY")) station.spinners.push({ node, axis: "z" });
    });
    station.variants[state] = holder;
    holder.visible = state === "idle" ? station.shown === holder : false;
    parent.add(holder);
  }

  /** Copies one state's model of a station for its second machine, moved so the copy stands on the wrap's middle. */
  private standCopy(copy: Station, state: StationState, model: THREE.Object3D, base: string, wrap: THREE.Group) {
    const from = this.stage.layout.stations[base]!;
    const twin = model.clone(true);
    twin.visible = true;
    const held = new THREE.Group();
    held.position.copy(place(from.at[0], from.at[1])).negate();
    held.add(twin);
    this.stand(copy, state, twin, held, wrap);
  }

  /**
   * Stands a second machine of a station in the spare bay, or clears the bay with null.
   * It is the station's own model again, moved over, and it grows in so it does not pop.
   */
  setSecond(base: string | null) {
    if ((this.second?.base ?? null) === base) return;
    if (this.second) {
      const id = `${this.second.base}-2`;
      for (const entry of this.sprays.filter((spray) => spray.station === id))
        this.stage.scene.remove(entry.spray.points);
      this.sprays = this.sprays.filter((spray) => spray.station !== id);
      delete this.stations[id];
      delete this.stage.layout.stations[id];
      this.leaving.push(this.second);
      this.second = null;
    }
    const from = base ? this.stage.layout.stations[base] : undefined;
    const first = base ? this.stations[base] : undefined;
    const bay = this.stage.layout.spots.spare;
    if (!base || !from || !first || !bay) return;
    const id = `${base}-2`;
    const [dx, dy] = [bay[0] - from.at[0], bay[1] - from.at[1]];
    // Its lane keeps to the bay's own length, so its carts stay clear of the bench's on one side and the wall on the other.
    const within = (x: number) => Math.min(bay[0] + SECOND_LANE[1], Math.max(bay[0] + SECOND_LANE[0], x));
    this.stage.layout.stations[id] = {
      at: [bay[0], bay[1]],
      in: [within(from.in[0] + dx), from.in[1] + dy],
      out: [within(from.out[0] + dx), from.out[1] + dy],
      work: [from.work[0] + dx, from.work[1] + dy, from.work[2]],
      crew: (from.crew ?? []).map(([x, y, facing]) => [x + dx, y + dy, facing])
    };
    // The wrap sits on the bay's middle, so the machine grows from where it stands.
    const wrap = new THREE.Group();
    wrap.position.copy(place(bay[0], bay[1]));
    wrap.scale.setScalar(0.001);
    this.stage.scene.add(wrap);
    const spot = this.stage.layout.stations[id]!;
    const work = place(spot.work[0], spot.work[1], spot.work[2]);
    // Its model on show is set below, once the idle copy stands.
    const copy: Station = {
      variants: {},
      shown: new THREE.Group(),
      spinners: [],
      speed: 0,
      angle: 0,
      work,
      heat: 0,
      smoke: 0,
      state: "idle"
    };
    for (const state of STATES) {
      const model = first.variants[state];
      if (model) this.standCopy(copy, state, model, base, wrap);
    }
    copy.shown = copy.variants.idle!;
    copy.shown.visible = true;
    this.stations[id] = copy;
    this.addSprays(id, work, base);
    this.second = { base, wrap, grown: 0 };
  }

  private addSprays(id: string, work: THREE.Vector3, sort = id) {
    const sparks = (color: THREE.Color, at: THREE.Vector3, power: number) =>
      this.spray(id, "heat", at, {
        count: 70,
        size: 0.09,
        color,
        rate: 55,
        gravity: -7,
        lifetime: 0.7,
        additive: true,
        launch: (v) => v.set((Math.random() - 0.5) * power, Math.random() * power, (Math.random() - 0.5) * power)
      });
    if (sort === "welder")
      sparks(new THREE.Color(6, 3.2, 1.2), work.clone().add(new THREE.Vector3(-0.15, 0.25, 0)), 3.2);
    if (sort === "saw") sparks(new THREE.Color(7, 2.6, 0.5), work.clone().add(new THREE.Vector3(0.15, 0.05, 0.2)), 2.6);
    if (sort === "paint") {
      this.spray(id, "heat", work.clone().add(new THREE.Vector3(0.75, 0, 0.9)), {
        count: 50,
        size: 0.5,
        color: new THREE.Color(0.9, 0.25, 0.2),
        rate: 26,
        gravity: 0.1,
        lifetime: 1.3,
        opacity: 0.16,
        launch: (v) => v.set(-0.9 - Math.random() * 0.5, (Math.random() - 0.5) * 0.5, -1.0 - Math.random() * 0.4)
      });
    }
    // A broken machine smokes.
    this.spray(id, "smoke", work.clone().add(new THREE.Vector3(0, 0.6, 0)), {
      count: 40,
      size: 1.1,
      color: new THREE.Color(0.12, 0.12, 0.13),
      rate: 9,
      gravity: 0.5,
      lifetime: 3.2,
      opacity: 0.2,
      launch: (v) => v.set((Math.random() - 0.5) * 0.4, 0.7 + Math.random() * 0.4, (Math.random() - 0.5) * 0.4)
    });
  }

  private spray(
    station: string,
    when: "heat" | "smoke",
    at: THREE.Vector3,
    options: {
      count: number;
      size: number;
      color: THREE.Color;
      rate: number;
      gravity: number;
      lifetime: number;
      opacity?: number;
      additive?: boolean;
      launch: (velocity: THREE.Vector3) => void;
    }
  ) {
    const positions = new Float32Array(options.count * 3).fill(-999);
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    const material = new THREE.PointsMaterial({
      size: options.size,
      color: options.color,
      map: this.dot,
      transparent: true,
      opacity: options.opacity ?? 1,
      depthWrite: false,
      blending: options.additive ? THREE.AdditiveBlending : THREE.NormalBlending
    });
    const points = new THREE.Points(geometry, material);
    points.position.copy(at);
    points.frustumCulled = false;
    this.stage.scene.add(points);
    this.sprays.push({
      station,
      when,
      spray: {
        points,
        positions,
        velocity: new Float32Array(options.count * 3),
        life: new Float32Array(options.count),
        next: 0,
        owed: 0,
        rate: options.rate,
        gravity: options.gravity,
        lifetime: options.lifetime,
        launch: options.launch
      }
    });
  }

  draw(frame: Frame, dt: number) {
    // A second machine eases onto its bay, and eases away when it is sent back.
    if (this.second) {
      this.second.grown = damp(this.second.grown, 1, 5, dt);
      this.second.wrap.scale.setScalar(Math.max(0.001, this.second.grown));
    }
    this.leaving = this.leaving.filter((gone) => {
      gone.grown = damp(gone.grown, 0, 7, dt);
      gone.wrap.scale.setScalar(Math.max(0.001, gone.grown));
      if (gone.grown > 0.01) return true;
      this.stage.scene.remove(gone.wrap);
      return false;
    });
    let arc = 0;
    for (const [id, station] of Object.entries(this.stations)) {
      const state = frame.stations[id] ?? "idle";
      station.state = state;
      // Until a state's own model has loaded, the idle one stands in for it.
      const model = station.variants[state] ?? station.variants.idle!;
      if (model !== station.shown) {
        station.shown.visible = false;
        model.visible = true;
        station.shown = model;
      }
      // Machines wind up and down; they do not start at full speed.
      station.speed = damp(station.speed, state === "running" ? 1 : 0, 2.2, dt);
      station.heat = damp(station.heat, state === "running" ? 1 : 0, 4, dt);
      station.smoke = damp(station.smoke, state === "down" ? 1 : 0, 2, dt);
      station.angle += station.speed * dt * 14;
      for (const spinner of station.spinners) spinner.node.rotation[spinner.axis] = station.angle;
      if (id === "welder" && station.heat > 0.02) {
        this.arc.position.copy(station.work).add(new THREE.Vector3(-0.15, 0.35, 0));
        arc = station.heat * (7 + 12 * Math.abs(Math.sin(this.stage.clock * 47) * Math.sin(this.stage.clock * 13.3)));
      }
    }
    this.arc.intensity = arc;

    const velocity = new THREE.Vector3();
    for (const { spray, station, when } of this.sprays) {
      const level = this.stations[station]![when];
      spray.owed += spray.rate * level * dt;
      const count = spray.life.length;
      while (spray.owed >= 1) {
        spray.owed -= 1;
        const i = spray.next;
        spray.next = (spray.next + 1) % count;
        spray.launch(velocity);
        spray.velocity.set([velocity.x, velocity.y, velocity.z], i * 3);
        spray.positions.set([0, 0, 0], i * 3);
        spray.life[i] = spray.lifetime * (0.6 + Math.random() * 0.4);
      }
      for (let i = 0; i < count; i++) {
        if (spray.life[i]! <= 0) continue;
        spray.life[i]! -= dt;
        if (spray.life[i]! <= 0) {
          spray.positions[i * 3 + 1] = -999;
          continue;
        }
        spray.velocity[i * 3 + 1]! += spray.gravity * dt;
        for (let axis = 0; axis < 3; axis++) spray.positions[i * 3 + axis]! += spray.velocity[i * 3 + axis]! * dt;
      }
      (spray.points.geometry.getAttribute("position") as THREE.BufferAttribute).needsUpdate = true;
    }
  }
}
