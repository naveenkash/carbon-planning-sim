// SPDX-License-Identifier: AGPL-3.0-only
// The workshop as a 3D scene you can walk a camera around. It draws whatever
// `frameAt` says the floor looks like, and eases everything toward it, so
// nothing on screen ever jumps.
//
// This class owns the parts and says in what order they are built and drawn.
// Each part keeps one thing: see the files beside this one.
import type * as THREE from "three";
import type { BayStock } from "../bays.ts";
import type { Frame, Layout } from "../playback.ts";
import { CameraRig } from "./camera.ts";
import { Figures } from "./figures.ts";
import { Hands } from "./hands.ts";
import { Lighting } from "./lighting.ts";
import { place } from "./maths.ts";
import { Movers } from "./movers.ts";
import { pinLabels } from "./overlay.ts";
import { Rings } from "./rings.ts";
import { Stage } from "./stage.ts";
import { Stations } from "./stations.ts";
import { StockBays } from "./stock.ts";
import type { Held, Under } from "./types.ts";
import { Walls } from "./walls.ts";
import { castShadows, LATE_STATES, loadModels, modelUrl } from "./world.ts";

export type { Held, Under } from "./types.ts";

export class FloorScene {
  private stage: Stage;
  private lights: Lighting;
  private machines: Stations;
  private rig: CameraRig;
  private walls: Walls;
  private crew: Figures;
  private carts: Movers;
  private bays: StockBays;
  private grip: Hands;
  private ripples: Rings;

  /** Called when a model that loads late is in the scene, so a floor at rest is drawn again. */
  onArrive: (() => void) | null = null;

  private constructor(host: HTMLElement, overlay: HTMLElement, layout: Layout) {
    this.stage = new Stage(host, overlay, layout);
    this.lights = new Lighting(this.stage);
    this.machines = new Stations(this.stage);
    this.rig = new CameraRig(this.stage);
    this.walls = new Walls(this.stage);
    this.crew = new Figures(this.stage, this.machines);
    this.carts = new Movers(this.stage);
    this.bays = new StockBays(this.stage);
    this.grip = new Hands(this.stage, this.rig, this.machines, this.crew, this.carts, this.bays);
    this.ripples = new Rings(this.stage);
  }

  /** Loads the layout and every model, then builds the scene. */
  static async open(
    host: HTMLElement,
    overlay: HTMLElement,
    base: string,
    onProgress: (share: number) => void
  ): Promise<FloorScene> {
    const { layout, models, loader } = await loadModels(base, onProgress);
    const scene = new FloorScene(host, overlay, layout);
    scene.build(models);
    // The land around the workshop is scenery: the game plays without it, so it may load late or not at all.
    loader.loadAsync(modelUrl(base, "environment.glb")).then(
      (gltf) => {
        scene.lights.addSurroundings(gltf.scene);
        scene.onArrive?.();
      },
      () => undefined
    );
    // So are a station's running and broken-down models: every station stands idle until a week runs.
    for (const id of Object.keys(layout.stations)) {
      for (const state of LATE_STATES) {
        loader.loadAsync(modelUrl(base, `${id}_${state}.glb`)).then(
          (gltf) => {
            if (scene.stage.disposed) return;
            castShadows({ [state]: gltf.scene });
            scene.machines.addVariant(id, state, gltf.scene);
            scene.onArrive?.();
          },
          () => undefined
        );
      }
    }
    return scene;
  }

  private build(models: Record<string, THREE.Object3D>) {
    castShadows(models);

    const floor = models.floor!;
    this.stage.scene.add(floor);
    this.walls.build(floor);
    this.lights.lamps(floor);
    this.machines.build(models);

    for (const prop of this.stage.layout.props) this.stage.props[prop] = models[`prop_${prop}`]!;
    this.bays.build();
    this.grip.listen();
    this.crew.build(models);
    this.carts.build(models);
    this.lights.buildSky();
  }

  // What the page reads and sets. Each belongs to a part; the page only knows the scene.

  get layout(): Layout {
    return this.stage.layout;
  }

  /** The crew by name, in a fixed order: it decides which model each person gets. */
  get cast(): string[] {
    return this.crew.cast;
  }
  set cast(names: string[]) {
    this.crew.cast = names;
  }

  /** Told which bay the pointer is over, and which one was clicked. */
  set onBay(told: ((itemId: string | null) => void) | null) {
    this.bays.onBay = told;
  }
  set onBayClick(told: ((itemId: string) => void) | null) {
    this.bays.onBayClick = told;
  }

  /** True while people and carts can be picked up: between weeks, not while one plays. */
  get hands(): boolean {
    return this.grip.on;
  }
  set hands(on: boolean) {
    this.grip.on = on;
  }

  /** Asked when something is picked up. False leaves it where it is. */
  set onGrab(asked: ((held: Held) => boolean) | null) {
    this.grip.onGrab = asked;
  }
  /** Asked what a drop here would do: true it works, false it is refused, null nothing happens here. */
  set onOver(asked: ((held: Held, under: Under | null) => boolean | null) | null) {
    this.grip.onOver = asked;
  }
  /** Told of the drop. True when the move was made. */
  set onDrop(told: ((held: Held, under: Under | null) => boolean) | null) {
    this.grip.onDrop = told;
  }
  /** Told of a click on something on the floor. */
  set onPick(told: ((under: Under) => void) | null) {
    this.grip.onPick = told;
  }

  // What the development tools read through window.__floor.

  get host() {
    return this.stage.host;
  }
  get renderer() {
    return this.stage.renderer;
  }
  get scene() {
    return this.stage.scene;
  }
  get camera() {
    return this.stage.camera;
  }
  get props() {
    return this.stage.props;
  }
  get people() {
    return this.crew.people;
  }
  get figures() {
    return this.crew.figures;
  }
  get movers() {
    return this.carts.movers;
  }
  get forklift() {
    return this.carts.forklift;
  }
  get stock() {
    return this.bays.stock;
  }
  aim(): THREE.Ray | null {
    return this.stage.aim();
  }

  /** True while something moves by itself: the camera in flight, rings spreading, the forklift on its round. */
  get busy(): boolean {
    return (
      this.grip.held !== null ||
      this.crew.walking ||
      this.grip.markShown > 0.01 ||
      this.rig.flight !== null ||
      this.ripples.rings.length > 0 ||
      this.machines.leaving.length > 0 ||
      (this.machines.second !== null && this.machines.second.grown < 0.995)
    );
  }

  /**
   * Stands a second machine of a station in the spare bay, or clears the bay with null.
   * It is the station's own model again, moved over, and it grows in so it does not pop.
   */
  setSecond(base: string | null) {
    this.machines.setSecond(base);
  }

  /** Glides the camera back to the view of the whole floor. */
  home() {
    this.rig.home();
  }

  /** Glides the camera to the warehouse corner, where the stock stands. */
  warehouse() {
    this.rig.warehouse();
  }

  /** Glides the camera to look at one station or spot. */
  focus(stationId: string) {
    this.rig.focus(stationId);
  }

  /** Sets what stands in the stock bays, or null to clear them and their paint. */
  setStock(stock: BayStock[] | null) {
    this.bays.setStock(stock);
  }

  /** Lights one bay, as the pointer does: the page calls it for the row the pointer is on. */
  setHot(itemId: string | null) {
    this.bays.setHot(itemId);
  }

  /** The station drawn at a point of the picture, in the picture's own pixels: the nearest one within reach, as the pointer finds it. */
  stationAt(x: number, y: number): string | null {
    return this.stage.stationAt(x, y);
  }

  /** Where a station or spot is on the page, in pixels from the floor's corner. Null when it is out of view. */
  screenOf(where: string): { x: number; y: number } | null {
    const at = this.stage.spotOf(where);
    if (!at) return null;
    const point = this.stage.project(place(at[0], at[1], 0.8));
    return point.shown ? { x: point.x, y: point.y } : null;
  }

  /** Sends rings out across the floor from a station or spot, to show that something happened there. */
  ping(where: string, tone: "good" | "bad" | "plain" = "plain") {
    this.ripples.ping(where, tone);
  }

  /**
   * Draws one frame.
   * @param snap - true when the picture jumped (a seek), so nothing should glide to its new place.
   */
  draw(frame: Frame, dt: number, snap = false) {
    this.stage.clock += dt;
    this.stage.keepPace(dt);
    this.rig.update(dt);

    this.lights.light(frame, dt, snap);
    this.machines.draw(frame, dt);
    this.crew.draw(frame, dt, snap, this.grip.held?.node ?? null);
    this.carts.drive(frame, dt, snap);
    this.carts.draw(frame, dt, snap, this.grip.held);
    this.bays.draw(dt);
    this.walls.draw(frame, dt);
    this.ripples.draw(dt);
    this.grip.draw(dt);
    this.stage.composer.render(dt);
    pinLabels(this.stage);
  }

  dispose() {
    this.stage.disposed = true;
    this.rig.controls.dispose();
    this.machines.dot.dispose();
    this.ripples.ringShape.dispose();
    this.stage.dispose();
  }
}
