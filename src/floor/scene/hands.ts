// SPDX-License-Identifier: AGPL-3.0-only
// The player's hands: pressing, picking up and putting down people and carts on the floor.
import * as THREE from "three";
import type { CameraRig } from "./camera.ts";
import { CARRIED_KEY, STATION_REACH } from "./constants.ts";
import type { Figures } from "./figures.ts";
import { damp, place } from "./maths.ts";
import type { Movers } from "./movers.ts";
import type { Stage } from "./stage.ts";
import type { Stations } from "./stations.ts";
import type { StockBays } from "./stock.ts";
import type { Carried, Held, Under } from "./types.ts";

const sameUnder = (a: Under | null, b: Under | null) => JSON.stringify(a) === JSON.stringify(b);
/** How far the pointer goes before a press becomes a carry. */
const CARRY_AFTER = 5;

export class Hands {
  /** True while people and carts can be picked up: between weeks, not while one plays. */
  on = false;
  /** Asked when something is picked up. False leaves it where it is. */
  onGrab: ((held: Held) => boolean) | null = null;
  /** Asked what a drop here would do: true it works, false it is refused, null nothing happens here. */
  onOver: ((held: Held, under: Under | null) => boolean | null) | null = null;
  /** Told of the drop. True when the move was made. */
  onDrop: ((held: Held, under: Under | null) => boolean) | null = null;
  /** Told of a click on something on the floor. */
  onPick: ((under: Under) => void) | null = null;
  press: { under: Under; x: number; y: number } | null = null;
  held: Carried | null = null;
  private mark: THREE.Mesh | null = null;
  markShown = 0;
  over: Under | null = null;

  constructor(
    private stage: Stage,
    private rig: CameraRig,
    private machines: Stations,
    private crew: Figures,
    private carts: Movers,
    private bays: StockBays
  ) {}

  /** Listens to the pointer on the picture, and makes the ring that marks what it is on. */
  listen() {
    const canvas = this.stage.renderer.domElement;
    canvas.addEventListener("pointermove", (event) => {
      this.stage.pointer = { x: event.offsetX, y: event.offsetY, downAt: this.stage.pointer?.downAt ?? null };
    });
    canvas.addEventListener("pointerleave", () => {
      if (!this.held && !this.press) this.stage.pointer = null;
    });
    // Before the camera's own handler, so a press on a person or a cart carries it and does not turn the view.
    canvas.addEventListener(
      "pointerdown",
      (event) => {
        this.stage.pointer = { x: event.offsetX, y: event.offsetY, downAt: [event.offsetX, event.offsetY] };
        if (event.button !== 0) return;
        const under = this.under(null);
        if (!under) return;
        this.press = { under, x: event.offsetX, y: event.offsetY };
        if (this.on && (under.type === "person" || under.type === "cart")) {
          this.rig.controls.enabled = false;
          canvas.setPointerCapture(event.pointerId);
        }
      },
      { capture: true }
    );
    canvas.addEventListener("pointermove", (event) => {
      const press = this.press;
      if (!press || this.held || this.rig.controls.enabled) return;
      if (Math.hypot(event.offsetX - press.x, event.offsetY - press.y) < CARRY_AFTER) return;
      this.lift(press.under);
    });
    const release = (event: PointerEvent) => {
      const from = this.stage.pointer?.downAt;
      this.stage.pointer = { x: event.offsetX, y: event.offsetY, downAt: null };
      const press = this.press;
      this.press = null;
      this.rig.controls.enabled = true;
      if (canvas.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
      if (this.held) {
        this.putDown();
        return;
      }
      const still = from && Math.hypot(event.offsetX - from[0], event.offsetY - from[1]) < CARRY_AFTER;
      if (!still) return;
      // A drag turns the camera; only a press that stayed put is a click.
      if (this.bays.hovered) this.bays.onBayClick?.(this.bays.hovered);
      else if (press) this.onPick?.(press.under);
    };
    canvas.addEventListener("pointerup", release);
    canvas.addEventListener("pointercancel", release);
    this.mark = new THREE.Mesh(
      new THREE.RingGeometry(0.8, 1, 72),
      new THREE.MeshBasicMaterial({
        color: 0xffffff,
        transparent: true,
        opacity: 0,
        depthWrite: false,
        side: THREE.DoubleSide,
        fog: false
      })
    );
    this.mark.rotation.x = -Math.PI / 2;
    this.mark.renderOrder = 6;
    this.mark.visible = false;
    this.stage.scene.add(this.mark);
  }

  /**
   * What the pointer is on. A carried person can only go to a station, and a carried cart only onto
   * another cart, so those are all that is looked for while one is in hand.
   */
  private under(held: Held | null): Under | null {
    const ray = this.stage.aim();
    if (!ray) return null;
    let best: { under: Under; far: number } | null = null;
    // Of two things close together, the one the pointer is nearest the middle of is meant.
    const offer = (under: Under, at: THREE.Vector3, reach: number) => {
      const far = ray.distanceSqToPoint(at) / (reach * reach);
      if (far > 1) return;
      if (!best || far < best.far) best = { under, far };
    };
    const up = new THREE.Vector3();
    if (held?.type !== "person") {
      for (const [key, mover] of this.carts.movers) {
        if (!key.startsWith("job:") || mover.size < 0.5) continue;
        const jobId = key.slice(4);
        if (held?.type === "cart" && held.jobId === jobId) continue;
        offer({ type: "cart", jobId }, up.copy(mover.node.position).setY(0.55), 0.8);
      }
    }
    if (!held) {
      for (const figure of this.crew.figures.values()) {
        if (figure.place && figure.shown > 0.5)
          offer(
            { type: "person", place: figure.place, who: figure.name },
            up.copy(figure.node.position).setY(0.95),
            0.52
          );
      }
    }
    if (best) return (best as { under: Under }).under;
    if (held?.type === "cart") return null;
    const floor = this.stage.ground(ray);
    if (!floor) return null;
    let near: { place: string; far: number } | null = null;
    for (const [stationId, spot] of Object.entries(this.stage.layout.stations)) {
      const far = Math.hypot(floor.x - spot.at[0], -floor.z - spot.at[1]);
      if (far < STATION_REACH && (!near || far < near.far)) near = { place: stationId, far };
    }
    if (near) return { type: "station", place: (near as { place: string }).place };
    const spare = this.stage.layout.spots.spare;
    if (!held && spare && !this.machines.second && Math.hypot(floor.x - spare[0], -floor.z - spare[1]) < 2.1)
      return { type: "spare" };
    return null;
  }

  /** Picks up what was pressed, if the game lets it go. */
  private lift(under: Under) {
    if (under.type !== "person" && under.type !== "cart") return;
    const what: Held =
      under.type === "person"
        ? { type: "person", place: under.place, who: under.who }
        : { type: "cart", jobId: under.jobId };
    if (!this.onGrab?.(what)) {
      this.press = null;
      this.rig.controls.enabled = true;
      return;
    }
    // The hint about picking things up has done its work.
    this.stage.host.dataset.carried = "true";
    try {
      localStorage.setItem(CARRIED_KEY, "1");
    } catch {
      // A blocked store only means the hint shows again.
    }
    if (what.type === "cart") {
      const mover = this.carts.movers.get(`job:${what.jobId}`);
      if (!mover) return;
      const origin = mover.node.position.clone();
      this.held = { what, node: null, origin, at: origin.clone(), under: null, ok: null };
      return;
    }
    // The figure itself is carried: nobody is copied, so nobody can be left behind or swapped.
    const figure = this.crew.figures.get(what.who);
    if (!figure) return;
    const origin = figure.node.position.clone().setY(0);
    this.held = { what, node: figure.node, origin, at: origin.clone(), under: null, ok: null };
  }

  /** Puts down what is carried, where the pointer is. A person then walks to where the crew plan has them. */
  private putDown() {
    const held = this.held;
    if (!held) return;
    this.held = null;
    this.onDrop?.(held.what, held.under);
  }

  /** Moves what is carried and marks where it would land. */
  draw(dt: number) {
    const canvas = this.stage.renderer.domElement;
    const held = this.held;
    let markAt: THREE.Vector3 | null = null;
    let markSize = 1;
    let markColor = 0xffffff;
    if (held) {
      const ray = this.stage.aim();
      const floor = ray ? this.stage.ground(ray) : null;
      if (floor) {
        held.at.x = damp(held.at.x, THREE.MathUtils.clamp(floor.x, -15, 15), 18, dt);
        held.at.z = damp(held.at.z, THREE.MathUtils.clamp(floor.z, -11, 11), 18, dt);
      }
      if (held.node) {
        held.node.position.set(held.at.x, damp(held.node.position.y, 0.42, 10, dt), held.at.z);
        held.node.rotation.z = Math.sin(this.stage.clock * 5) * 0.05;
      }
      const under = this.under(held.what);
      if (!sameUnder(under, held.under)) {
        held.under = under;
        held.ok = this.onOver?.(held.what, under) ?? null;
      }
      if (under && held.ok !== null) {
        markColor = held.ok ? 0x4ade80 : 0xff6b5e;
        if (under.type === "station") {
          const at = this.stage.layout.stations[under.place]?.at;
          if (at) markAt = place(at[0], at[1], 0.07);
          markSize = 2.3;
        } else if (under.type === "cart") {
          const mover = this.carts.movers.get(`job:${under.jobId}`);
          if (mover) markAt = mover.goal.clone().setY(0.07);
          markSize = 1.15;
        }
      }
    } else if (this.on && !this.press) {
      // Nothing in hand: a faint ring shows what can be picked up.
      const under = this.stage.pointer && !this.stage.pointer.downAt ? this.under(null) : null;
      if (!sameUnder(under, this.over)) this.over = under;
      if (under?.type === "cart") {
        const mover = this.carts.movers.get(`job:${under.jobId}`);
        if (mover) markAt = mover.node.position.clone().setY(0.07);
        markSize = 1.05;
      } else if (under?.type === "person") {
        const figure = this.crew.figures.get(under.who);
        if (figure) markAt = figure.node.position.clone().setY(0.07);
        markSize = 0.5;
      } else if (under?.type === "spare") {
        const spare = this.stage.layout.spots.spare!;
        markAt = place(spare[0], spare[1], 0.07);
        markSize = 1.9;
      }
    } else this.over = null;
    canvas.style.cursor = held
      ? "grabbing"
      : this.over?.type === "cart" || this.over?.type === "person"
        ? "grab"
        : this.over?.type === "spare"
          ? "pointer"
          : "";

    if (this.mark) {
      const material = this.mark.material as THREE.MeshBasicMaterial;
      this.markShown = damp(this.markShown, markAt ? 1 : 0, 10, dt);
      if (markAt) {
        this.mark.position.copy(markAt);
        material.color.lerp(new THREE.Color(markColor), 1 - Math.exp(-12 * dt));
        const size = this.mark.scale.x;
        this.mark.scale.setScalar(this.markShown < 0.05 ? markSize : damp(size, markSize, 12, dt));
      }
      material.opacity = this.markShown * (held ? 0.9 : 0.5) * (0.82 + 0.18 * Math.sin(this.stage.clock * 4));
      this.mark.visible = this.markShown > 0.01;
    }
  }
}
