// SPDX-License-Identifier: AGPL-3.0-only
// The workshop as a 3D scene you can walk a camera around. It draws whatever
// `frameAt` says the floor looks like, and eases everything toward it, so
// nothing on screen ever jumps.
import * as THREE from "three";
import { BAYS, type Bay, type BayStock, LABEL_DEPTH, shownIn } from "./bays.ts";
import { waitingSpot } from "./queues.ts";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { FORK_REACH, FORKLIFT_PARK, type Frame, type Layout, type StationState } from "./playback.ts";

const STATES: StationState[] = ["idle", "running", "down"];
const WALL_HEIGHT = 4.6;
const DOOR_HEIGHT = 3.6;
/** How much of a wall is left standing when it drops out of the camera's way. */
const WALL_LOW = 0.1;
/** The view of the warehouse corner: the stock bays in front of the racking. */
const WAREHOUSE = { position: new THREE.Vector3(-6.9, 16.6, 4.6), target: new THREE.Vector3(-8.3, 0.2, -4.1) };
const HOME = { position: new THREE.Vector3(23.1, 23.1, 27.5), target: new THREE.Vector3(0, 0.5, 0.5) };
/** How far up the window the picture is moved, as a share of its height. */
const LIFT_SHARE = 0.075;
const SKY_DAY = { top: new THREE.Color(0x3f86d8), low: new THREE.Color(0xc4def3) };
const SKY_NIGHT = { top: new THREE.Color(0x02040b), low: new THREE.Color(0x111b36) };
const SKY_DUSK = new THREE.Color(0xffa76b);
const MOON = new THREE.Vector3(-12, 30, 14);
/** How high the forks hold a load when lowered under it, and how much further they raise it, in metres. */
const FORK_REST = 0.04;
const FORK_LIFT = 0.42;
const DAY = { sky: new THREE.Color(0xa9cdee), sun: new THREE.Color(0xfff1dd), ground: new THREE.Color(0x4a5a48) };
const NIGHT = { sky: new THREE.Color(0x0a1022), sun: new THREE.Color(0x6f8cff), ground: new THREE.Color(0x0b0f18) };

/** Moves `from` toward `to`, covering the same share of the gap per second at any frame rate. */
const damp = (from: number, to: number, rate: number, dt: number) =>
  from + (to - from) * (1 - Math.exp(-rate * dt));

const dampAngle = (from: number, to: number, rate: number, dt: number) => {
  const turn = ((((to - from) % (Math.PI * 2)) + Math.PI * 3) % (Math.PI * 2)) - Math.PI;
  return from + turn * (1 - Math.exp(-rate * dt));
};

/** Floor metres to scene space: the floor's y axis runs into the screen. */
const place = (x: number, y: number, height = 0) => new THREE.Vector3(x, height, -y);

type Wall = { node: THREE.Object3D; normal: THREE.Vector3; at: THREE.Vector3; up: number };
type Door = { node: THREE.Object3D; wall: Wall; at: THREE.Vector3; open: number };
type Station = {
  variants: Record<StationState, THREE.Object3D>;
  spinners: { node: THREE.Object3D; axis: "x" | "z" }[];
  speed: number;
  angle: number;
  work: THREE.Vector3;
  heat: number;
  smoke: number;
  state: StationState;
};
/** One person of the crew. The same figure stands, walks and is carried, so who is who never changes. */
type Figure = {
  name: string;
  node: THREE.Object3D;
  shown: number;
  /** The station they stand at, and which of its spots. Null while they are off the floor. */
  place: string | null;
  slot: number;
};
type Mover = {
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

/** Floor paint by what a bay needs: safety yellow, then orange and red as on the page. */
const PAINT = { ok: 0xf2c230, wanted: 0xff8a3d, short: 0xff5a4d } as const;

type Pad = {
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
export type Under = { type: "station"; place: string } | { type: "cart"; jobId: string } | { type: "person"; place: string; who: string } | { type: "spare" };
const sameUnder = (a: Under | null, b: Under | null) => JSON.stringify(a) === JSON.stringify(b);
/** How fast a person walks across the floor, in metres a second. */
const WALK_PACE = 5.5;
/** A cart sent to another standing place is rolled there: the jump in metres that counts as being sent, and the pace in metres a second. */
/** How near a station's middle the pointer must be, on the floor, to mean that station: metres. */
const STATION_REACH = 2.5;
const HOP_FROM = 0.6;
/** How far west and east of the spare bay's middle a second machine's way in and way out may be, in metres. */
const SECOND_LANE = [-1.7, 2.5] as const;
const HOP_PACE = 1.9;
/** How far the pointer goes before a press becomes a carry. */
const CARRY_AFTER = 5;

/** Set once the player has dragged the view, so the "Drag to look around" hint stays away. */
const LOOKED_KEY = "due-date:looked";
const CARRIED_KEY = "due-date:carried";

type Spray = {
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

/** Model files of the other people who can stand at a station. */
const CREW_LOOKS = ["prop_worker-2", "prop_worker-3", "prop_worker-4"];

export class FloorScene {
  readonly layout: Layout;
  private renderer: THREE.WebGLRenderer;
  private composer: EffectComposer;
  private bloom: UnrealBloomPass;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(32, 1, 0.2, 400);
  private controls: OrbitControls;
  private sun = new THREE.DirectionalLight(0xffffff, 3);
  private sky = new THREE.HemisphereLight(0xffffff, 0x444444, 0.7);
  private lampLights: THREE.PointLight[] = [];
  private lampGlow: THREE.MeshStandardMaterial | null = null;
  /** Windows and street lights of the surroundings, lit at night. */
  private landGlow: THREE.MeshStandardMaterial[] = [];
  private disposed = false;
  private pusher: THREE.Object3D | null = null;
  private walls: Wall[] = [];
  private doors: Door[] = [];
  private stations: Record<string, Station> = {};
  private sprays: { spray: Spray; station: string; when: "heat" | "smoke" }[] = [];
  /** The second machine in the spare bay, and any that is on its way out. */
  private second: { base: string; wrap: THREE.Group; grown: number } | null = null;
  private leaving: { base: string; wrap: THREE.Group; grown: number }[] = [];
  /** The people models the crew's figures are copied from. */
  private people: THREE.Object3D[] = [];
  /** The crew by name, in a fixed order: it decides which model each person gets. */
  cast: string[] = [];
  private figures = new Map<string, Figure>();
  /** True while a figure walks, grows or shrinks. */
  private walking = false;
  private arc = new THREE.PointLight(0x9fc4ff, 0, 9, 1.6);
  private props: Record<string, THREE.Object3D> = {};
  private movers = new Map<string, Mover>();
  private night = 0;
  private lampsOn = 0;
  private poolGlow: THREE.MeshBasicMaterial | null = null;
  private flight: { position: THREE.Vector3; target: THREE.Vector3 } | null = null;
  /** The models standing in the stock bays, and how far each has grown in. */
  private stock: { itemId: string; index: number; node: THREE.Object3D; shown: number }[] = [];
  private stockNow = new Map<string, BayStock>();
  /** The paint of each bay: its outline, the tint that fills it when pointed at, and its quantity. */
  private pads: Pad[] = [];
  private pointer: { x: number; y: number; downAt: [number, number] | null } | null = null;
  private hovered: string | null = null;
  private hot: string | null = null;
  /** Told which bay the pointer is over, and which one was clicked. */
  onBay: ((itemId: string | null) => void) | null = null;
  onBayClick: ((itemId: string) => void) | null = null;
  /** True while people and carts can be picked up: between weeks, not while one plays. */
  hands = false;
  /** Asked when something is picked up. False leaves it where it is. */
  onGrab: ((held: Held) => boolean) | null = null;
  /** Asked what a drop here would do: true it works, false it is refused, null nothing happens here. */
  onOver: ((held: Held, under: Under | null) => boolean | null) | null = null;
  /** Told of the drop. True when the move was made. */
  onDrop: ((held: Held, under: Under | null) => boolean) | null = null;
  /** Told of a click on something on the floor. */
  onPick: ((under: Under) => void) | null = null;
  private press: { under: Under; x: number; y: number } | null = null;
  private held: {
    what: Held;
    /** The figure carried for a person. A cart is its own mover. */
    node: THREE.Object3D | null;
    origin: THREE.Vector3;
    at: THREE.Vector3;
    under: Under | null;
    ok: boolean | null;
  } | null = null;
  private mark: THREE.Mesh | null = null;
  private markShown = 0;
  private over: Under | null = null;
  private clock = 0;
  private sunAt = new THREE.Vector3(22, 28, 9);
  private dome: THREE.ShaderMaterial | null = null;
  private stars: THREE.PointsMaterial | null = null;
  private clouds = new THREE.Group();
  private cloudColor = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, flatShading: true, fog: false });
  private forklift: { node: THREE.Object3D; goal: THREE.Vector3; heading: number; lift: number } | null = null;
  private rings: { mesh: THREE.Mesh; age: number }[] = [];
  private ringShape = new THREE.RingGeometry(0.86, 1, 64);
  private frames = 0;
  private spent = 0;
  private dot = softDot();
  private observer: ResizeObserver;

  private constructor(
    private host: HTMLElement,
    private overlay: HTMLElement,
    layout: Layout
  ) {
    this.layout = layout;
    this.renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.toneMapping = THREE.NeutralToneMapping;
    this.renderer.toneMappingExposure = 0.9;
    host.prepend(this.renderer.domElement);

    const target = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 });
    this.composer = new EffectComposer(this.renderer, target);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.28, 0.55, 2.4);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());

    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    pmrem.dispose();
    this.scene.background = DAY.sky.clone();
    this.scene.fog = new THREE.Fog(DAY.sky.clone(), 70, 190);

    this.sun.position.set(22, 28, 9);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(4096, 4096);
    // Wide enough that the nearest trees and neighbours cast shadows too.
    const reach = 46;
    Object.assign(this.sun.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 90 });
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.04;
    this.scene.add(this.sun, this.sun.target, this.sky, this.arc);

    // The camera starts high and far, then glides down to the floor.
    this.camera.position.set(48, 62, 66);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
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
      (window as unknown as Record<string, unknown>).lookFrom = (turn: number, tilt: number, far: number, x = 0, y = 0, up = 0.8) => {
        const target = place(x, y, up);
        const flat = Math.cos(tilt) * far;
        this.flight = {
          position: target.clone().add(new THREE.Vector3(Math.sin(turn) * flat, Math.sin(tilt) * far, Math.cos(turn) * flat)),
          target
        };
      };
    }

    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(host);
    this.resize();
  }

  /** Loads the layout and every model, then builds the scene. */
  static async open(
    host: HTMLElement,
    overlay: HTMLElement,
    base: string,
    onProgress: (share: number) => void
  ): Promise<FloorScene> {
    const layout: Layout = await (await fetch(`${base}layout.json`)).json();
    const names = [
      "floor",
      ...Object.keys(layout.stations).flatMap((id) => STATES.map((state) => `${id}_${state}`)),
      ...layout.props.map((prop) => `prop_${prop}`),
      // the worker with hands on a cart's bar
      "prop_worker-push",
      // more people, so a station's crew is not one person copied
      ...CREW_LOOKS
    ];
    const loader = new GLTFLoader();
    let done = 0;
    const models = await Promise.all(
      names.map(async (name) => {
        const gltf = await loader.loadAsync(`${base}${name}.glb`);
        onProgress(++done / names.length);
        return [name, gltf.scene] as const;
      })
    );
    const scene = new FloorScene(host, overlay, layout);
    scene.build(Object.fromEntries(models));
    // The land around the workshop is scenery: the game plays without it, so it may load late or not at all.
    loader.loadAsync(`${base}environment.glb`).then(
      (gltf) => scene.addSurroundings(gltf.scene),
      () => undefined
    );
    return scene;
  }

  /** Adds the land, trees and buildings around the workshop. Only what is near casts a shadow. */
  private addSurroundings(land: THREE.Object3D) {
    if (this.disposed) return;
    for (const part of land.children) {
      const near = part.name.startsWith("env_near");
      const lights = part.name.startsWith("env_lights");
      part.traverse((node) => {
        const mesh = node as THREE.Mesh;
        if (!mesh.isMesh) return;
        // Car glass is see-through: a shadow from it would black out the seats behind.
        const glass = (mesh.material as THREE.Material).transparent;
        mesh.castShadow = near && !glass;
        mesh.receiveShadow = !lights && !glass;
        if (lights) {
          const glow = (mesh.material as THREE.MeshStandardMaterial).clone();
          glow.emissiveIntensity = 0;
          mesh.material = glow;
          this.landGlow.push(glow);
        }
      });
    }
    this.scene.add(land);
  }

  private build(models: Record<string, THREE.Object3D>) {
    for (const model of Object.values(models)) {
      model.traverse((node) => {
        const mesh = node as THREE.Mesh;
        if (!mesh.isMesh) return;
        const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
        const solid = materials.every((material) => !material.transparent);
        mesh.castShadow = solid;
        mesh.receiveShadow = true;
      });
    }

    const floor = models.floor!;
    this.scene.add(floor);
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
      const at = this.layout.spots[spot];
      if (node && on && at) this.doors.push({ node, wall: on, at: place(at[0], at[1]), open: 0 });
    };
    door("door_ship", back, "ship");
    door("door_dock", left, "dock");
    // Roof beams would hang in mid air once a wall drops, so only their lamps stay.
    const roof = floor.getObjectByName("roof");
    if (roof) roof.visible = false;
    const lamps = floor.getObjectByName("lamps") as THREE.Mesh | undefined;
    if (lamps?.isMesh) {
      this.lampGlow = (lamps.material as THREE.MeshStandardMaterial).clone();
      lamps.material = this.lampGlow;
      lamps.castShadow = false;
      // With the roof hidden the lamp heads would hang in mid air as glowing dots, so they are never drawn:
      // at night the floor shows their light instead.
      lamps.visible = false;
    }
    // A soft pool of warm light on the floor under each lamp, seen only at night.
    const spot = document.createElement("canvas");
    spot.width = spot.height = 128;
    const ink = spot.getContext("2d")!;
    const fade = ink.createRadialGradient(64, 64, 0, 64, 64, 64);
    fade.addColorStop(0, "rgba(255, 226, 180, 1)");
    fade.addColorStop(0.45, "rgba(255, 226, 180, 0.42)");
    fade.addColorStop(1, "rgba(255, 226, 180, 0)");
    ink.fillStyle = fade;
    ink.fillRect(0, 0, 128, 128);
    this.poolGlow = new THREE.MeshBasicMaterial({
      map: new THREE.CanvasTexture(spot),
      transparent: true,
      opacity: 0,
      depthWrite: false,
      blending: THREE.AdditiveBlending
    });
    for (const x of [-6, 6]) {
      for (const y of [-4, 4]) {
        const light = new THREE.PointLight(0xffe9c8, 0, 30, 1.5);
        light.position.copy(place(x, y, 4));
        this.lampLights.push(light);
        this.scene.add(light);
        const pool = new THREE.Mesh(new THREE.CircleGeometry(5.2, 48), this.poolGlow);
        pool.rotation.x = -Math.PI / 2;
        pool.position.copy(place(x, y, 0.02));
        pool.renderOrder = 2;
        this.scene.add(pool);
      }
    }

    for (const [id, spot] of Object.entries(this.layout.stations)) {
      const variants = {} as Record<StationState, THREE.Object3D>;
      const spinners: Station["spinners"] = [];
      for (const state of STATES) {
        const model = models[`${id}_${state}`]!;
        model.visible = state === "idle";
        model.traverse((node) => {
          // Only the pivot turns. The mesh hanging from it shares its name's start and sits metres
          // off its own origin, so turning it too would swing the part out across the floor.
          if (!node.children.some((child) => child.name === `${node.name}_mesh`)) return;
          if (node.name.startsWith("spinX")) spinners.push({ node, axis: "x" });
          if (node.name.startsWith("spinY")) spinners.push({ node, axis: "z" });
        });
        variants[state] = model;
        this.scene.add(model);
      }
      const work = place(spot.work[0], spot.work[1], spot.work[2]);
      this.stations[id] = { variants, spinners, speed: 0, angle: 0, work, heat: 0, smoke: 0, state: "idle" };
      this.addSprays(id, work);
    }

    for (const prop of this.layout.props) this.props[prop] = models[`prop_${prop}`]!;
    this.pusher = models["prop_worker-push"] ?? null;

    // Every place stock can stand gets its model once; a bay then grows and empties by showing them.
    for (const bay of BAYS) {
      const model = this.props[bay.itemId];
      if (!model) continue;
      bay.slots.forEach(([x, y, facing], index) => {
        const node = model.clone(true);
        node.position.copy(place(x, y));
        node.rotation.y = facing;
        node.scale.setScalar(0.001);
        node.visible = false;
        this.scene.add(node);
        this.stock.push({ itemId: bay.itemId, index, node, shown: 0 });
      });
      this.pads.push(this.paintBay(bay));
    }
    const canvas = this.renderer.domElement;
    canvas.addEventListener("pointermove", (event) => {
      this.pointer = { x: event.offsetX, y: event.offsetY, downAt: this.pointer?.downAt ?? null };
    });
    canvas.addEventListener("pointerleave", () => {
      if (!this.held && !this.press) this.pointer = null;
    });
    // Before the camera's own handler, so a press on a person or a cart carries it and does not turn the view.
    canvas.addEventListener(
      "pointerdown",
      (event) => {
        this.pointer = { x: event.offsetX, y: event.offsetY, downAt: [event.offsetX, event.offsetY] };
        if (event.button !== 0) return;
        const under = this.under(null);
        if (!under) return;
        this.press = { under, x: event.offsetX, y: event.offsetY };
        if (this.hands && (under.type === "person" || under.type === "cart")) {
          this.controls.enabled = false;
          canvas.setPointerCapture(event.pointerId);
        }
      },
      { capture: true }
    );
    canvas.addEventListener("pointermove", (event) => {
      const press = this.press;
      if (!press || this.held || this.controls.enabled) return;
      if (Math.hypot(event.offsetX - press.x, event.offsetY - press.y) < CARRY_AFTER) return;
      this.lift(press.under);
    });
    const release = (event: PointerEvent) => {
      const from = this.pointer?.downAt;
      this.pointer = { x: event.offsetX, y: event.offsetY, downAt: null };
      const press = this.press;
      this.press = null;
      this.controls.enabled = true;
      if (canvas.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
      if (this.held) {
        this.putDown();
        return;
      }
      const still = from && Math.hypot(event.offsetX - from[0], event.offsetY - from[1]) < CARRY_AFTER;
      if (!still) return;
      // A drag turns the camera; only a press that stayed put is a click.
      if (this.hovered) this.onBayClick?.(this.hovered);
      else if (press) this.onPick?.(press.under);
    };
    canvas.addEventListener("pointerup", release);
    canvas.addEventListener("pointercancel", release);
    this.mark = new THREE.Mesh(
      new THREE.RingGeometry(0.8, 1, 72),
      new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide, fog: false })
    );
    this.mark.rotation.x = -Math.PI / 2;
    this.mark.renderOrder = 6;
    this.mark.visible = false;
    this.scene.add(this.mark);

    // The crew stand by their stations, on the side the carts come to, facing the machine.
    if (this.props.worker) this.people = [this.props.worker, ...CREW_LOOKS.map((name) => models[name]).filter((model) => model !== undefined)];

    const forklift = this.props.forklift;
    if (forklift) {
      const home = place(...FORKLIFT_PARK);
      forklift.position.copy(home);
      this.scene.add(forklift);
      forklift.rotation.y = Math.PI / 2;
      this.forklift = { node: forklift, goal: home.clone(), heading: Math.PI / 2, lift: 0 };
    }
    this.buildSky();
  }

  private buildSky() {
    this.dome = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      uniforms: { top: { value: SKY_DAY.top.clone() }, low: { value: SKY_DAY.low.clone() } },
      vertexShader: "varying float h; void main() { h = normalize(position).y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader:
        "uniform vec3 top; uniform vec3 low; varying float h; void main() { gl_FragColor = vec4(mix(low, top, smoothstep(0.0, 0.55, h)), 1.0); }"
    });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(330, 32, 16), this.dome);
    dome.renderOrder = -2;
    this.scene.add(dome);

    const spots = new Float32Array(500 * 3);
    for (let i = 0; i < 500; i++) {
      const around = Math.random() * Math.PI * 2;
      const up = 0.12 + Math.random() * 1.35;
      spots.set([Math.cos(around) * Math.cos(up) * 310, Math.sin(up) * 310, Math.sin(around) * Math.cos(up) * 310], i * 3);
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(spots, 3));
    this.stars = new THREE.PointsMaterial({ size: 1.8, sizeAttenuation: false, color: 0xdfe8ff, transparent: true, opacity: 0, fog: false, depthWrite: false });
    const stars = new THREE.Points(geometry, this.stars);
    stars.renderOrder = -1;
    this.scene.add(stars);

    // Clouds ring the yard, far enough out that the camera never flies through one.
    const puff = new THREE.IcosahedronGeometry(1, 1);
    for (let i = 0; i < 11; i++) {
      const cloud = new THREE.Group();
      const around = (i / 11) * Math.PI * 2 + Math.random() * 0.4;
      const far = 105 + Math.random() * 70;
      cloud.position.set(Math.cos(around) * far, 26 + Math.random() * 26, Math.sin(around) * far);
      const size = 5 + Math.random() * 5;
      for (let k = 0; k < 5; k++) {
        const part = new THREE.Mesh(puff, this.cloudColor);
        part.position.set((k - 2) * size * 0.75, (k % 2) * size * 0.25, (Math.random() - 0.5) * size);
        part.scale.set(size * (1 - Math.abs(k - 2) * 0.18), size * 0.6, size * 0.8);
        cloud.add(part);
      }
      this.clouds.add(cloud);
    }
    this.scene.add(this.clouds);
  }

  /**
   * Stands a second machine of a station in the spare bay, or clears the bay with null.
   * It is the station's own model again, moved over, and it grows in so it does not pop.
   */
  setSecond(base: string | null) {
    if ((this.second?.base ?? null) === base) return;
    if (this.second) {
      const id = `${this.second.base}-2`;
      for (const entry of this.sprays.filter((spray) => spray.station === id)) this.scene.remove(entry.spray.points);
      this.sprays = this.sprays.filter((spray) => spray.station !== id);
      delete this.stations[id];
      delete this.layout.stations[id];
      this.leaving.push(this.second);
      this.second = null;
    }
    const from = base ? this.layout.stations[base] : undefined;
    const first = base ? this.stations[base] : undefined;
    const bay = this.layout.spots.spare;
    if (!base || !from || !first || !bay) return;
    const id = `${base}-2`;
    const [dx, dy] = [bay[0] - from.at[0], bay[1] - from.at[1]];
    // Its lane keeps to the bay's own length, so its carts stay clear of the bench's on one side and the wall on the other.
    const within = (x: number) => Math.min(bay[0] + SECOND_LANE[1], Math.max(bay[0] + SECOND_LANE[0], x));
    this.layout.stations[id] = {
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
    const variants = {} as Record<StationState, THREE.Object3D>;
    const spinners: Station["spinners"] = [];
    for (const state of STATES) {
      const model = first.variants[state].clone(true);
      model.visible = true;
      model.traverse((node) => {
        if (!node.children.some((child) => child.name === `${node.name}_mesh`)) return;
        if (node.name.startsWith("spinX")) spinners.push({ node, axis: "x" });
        if (node.name.startsWith("spinY")) spinners.push({ node, axis: "z" });
      });
      const held = new THREE.Group();
      held.position.copy(place(from.at[0], from.at[1])).negate();
      held.add(model);
      held.visible = state === "idle";
      variants[state] = held;
      wrap.add(held);
    }
    this.scene.add(wrap);
    const spot = this.layout.stations[id]!;
    const work = place(spot.work[0], spot.work[1], spot.work[2]);
    this.stations[id] = { variants, spinners, speed: 0, angle: 0, work, heat: 0, smoke: 0, state: "idle" };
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
    if (sort === "welder") sparks(new THREE.Color(6, 3.2, 1.2), work.clone().add(new THREE.Vector3(-0.15, 0.25, 0)), 3.2);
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
    this.scene.add(points);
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

  private resize() {
    const width = Math.max(1, this.host.clientWidth);
    const height = Math.max(1, this.host.clientHeight);
    this.renderer.setSize(width, height);
    this.composer.setPixelRatio(this.renderer.getPixelRatio());
    this.composer.setSize(width, height);
    this.camera.aspect = width / height;
    // A tall window needs a wider lens to keep the whole floor in view.
    this.camera.fov = width / height < 1.2 ? 44 : 32;
    // The page's bottom panel covers the lowest part of the window, so the picture sits higher than centre:
    // the floor's near corner and its spare bay stay in view above the panel.
    const lift = Math.round(height * LIFT_SHARE);
    this.camera.setViewOffset(width, height, 0, lift, width, height);
    this.camera.updateProjectionMatrix();
  }

  /** Draws fewer pixels on a machine that cannot keep the picture smooth at full sharpness. */
  private keepPace(dt: number) {
    this.frames += 1;
    this.spent += dt;
    if (this.frames < 90) return;
    const perFrame = this.spent / this.frames;
    this.frames = 0;
    this.spent = 0;
    const ratio = this.renderer.getPixelRatio();
    if (perFrame > 1 / 40 && ratio > 1) {
      this.renderer.setPixelRatio(Math.max(1, ratio - 0.25));
      this.resize();
    }
  }

  /** True while something moves by itself: the camera in flight, rings spreading, the forklift on its round. */
  get busy(): boolean {
    return this.held !== null || this.walking || this.markShown > 0.01 || this.flight !== null || this.rings.length > 0 || this.leaving.length > 0 || (this.second !== null && this.second.grown < 0.995);
  }

  /** The line from the eye through the pointer. */
  private aim(): THREE.Ray | null {
    if (!this.pointer) return null;
    const ray = new THREE.Raycaster();
    ray.setFromCamera(
      new THREE.Vector2((this.pointer.x / this.host.clientWidth) * 2 - 1, -(this.pointer.y / this.host.clientHeight) * 2 + 1),
      this.camera
    );
    return ray.ray;
  }

  /** Where the pointer touches the floor. */
  private ground(ray: THREE.Ray): THREE.Vector3 | null {
    return ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3());
  }

  /**
   * What the pointer is on. A carried person can only go to a station, and a carried cart only onto
   * another cart, so those are all that is looked for while one is in hand.
   */
  private under(held: Held | null): Under | null {
    const ray = this.aim();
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
      for (const [key, mover] of this.movers) {
        if (!key.startsWith("job:") || mover.size < 0.5) continue;
        const jobId = key.slice(4);
        if (held?.type === "cart" && held.jobId === jobId) continue;
        offer({ type: "cart", jobId }, up.copy(mover.node.position).setY(0.55), 0.8);
      }
    }
    if (!held) {
      for (const figure of this.figures.values()) {
        if (figure.place && figure.shown > 0.5) offer({ type: "person", place: figure.place, who: figure.name }, up.copy(figure.node.position).setY(0.95), 0.52);
      }
    }
    if (best) return (best as { under: Under }).under;
    if (held?.type === "cart") return null;
    const floor = this.ground(ray);
    if (!floor) return null;
    let near: { place: string; far: number } | null = null;
    for (const [place, spot] of Object.entries(this.layout.stations)) {
      const far = Math.hypot(floor.x - spot.at[0], -floor.z - spot.at[1]);
      if (far < STATION_REACH && (!near || far < near.far)) near = { place, far };
    }
    if (near) return { type: "station", place: (near as { place: string }).place };
    const spare = this.layout.spots.spare;
    if (!held && spare && !this.second && Math.hypot(floor.x - spare[0], -floor.z - spare[1]) < 2.1) return { type: "spare" };
    return null;
  }

  /** Picks up what was pressed, if the game lets it go. */
  private lift(under: Under) {
    if (under.type !== "person" && under.type !== "cart") return;
    const what: Held = under.type === "person" ? { type: "person", place: under.place, who: under.who } : { type: "cart", jobId: under.jobId };
    if (!this.onGrab?.(what)) {
      this.press = null;
      this.controls.enabled = true;
      return;
    }
    // The hint about picking things up has done its work.
    this.host.dataset.carried = "true";
    try {
      localStorage.setItem(CARRIED_KEY, "1");
    } catch {
      // A blocked store only means the hint shows again.
    }
    if (what.type === "cart") {
      const mover = this.movers.get(`job:${what.jobId}`);
      if (!mover) return;
      const origin = mover.node.position.clone();
      this.held = { what, node: null, origin, at: origin.clone(), under: null, ok: null };
      return;
    }
    // The figure itself is carried: nobody is copied, so nobody can be left behind or swapped.
    const figure = this.figures.get(what.who);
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
  private drawHands(dt: number) {
    const canvas = this.renderer.domElement;
    const held = this.held;
    let markAt: THREE.Vector3 | null = null;
    let markSize = 1;
    let markColor = 0xffffff;
    if (held) {
      const ray = this.aim();
      const floor = ray ? this.ground(ray) : null;
      if (floor) {
        held.at.x = damp(held.at.x, THREE.MathUtils.clamp(floor.x, -15, 15), 18, dt);
        held.at.z = damp(held.at.z, THREE.MathUtils.clamp(floor.z, -11, 11), 18, dt);
      }
      if (held.node) {
        held.node.position.set(held.at.x, damp(held.node.position.y, 0.42, 10, dt), held.at.z);
        held.node.rotation.z = Math.sin(this.clock * 5) * 0.05;
      }
      const under = this.under(held.what);
      if (!sameUnder(under, held.under)) {
        held.under = under;
        held.ok = this.onOver?.(held.what, under) ?? null;
      }
      if (under && held.ok !== null) {
        markColor = held.ok ? 0x4ade80 : 0xff6b5e;
        if (under.type === "station") {
          const at = this.layout.stations[under.place]?.at;
          if (at) markAt = place(at[0], at[1], 0.07);
          markSize = 2.3;
        } else if (under.type === "cart") {
          const mover = this.movers.get(`job:${under.jobId}`);
          if (mover) markAt = mover.goal.clone().setY(0.07);
          markSize = 1.15;
        }
      }
    } else if (this.hands && !this.press) {
      // Nothing in hand: a faint ring shows what can be picked up.
      const under = this.pointer && !this.pointer.downAt ? this.under(null) : null;
      if (!sameUnder(under, this.over)) this.over = under;
      if (under?.type === "cart") {
        const mover = this.movers.get(`job:${under.jobId}`);
        if (mover) markAt = mover.node.position.clone().setY(0.07);
        markSize = 1.05;
      } else if (under?.type === "person") {
        const figure = this.figures.get(under.who);
        if (figure) markAt = figure.node.position.clone().setY(0.07);
        markSize = 0.5;
      } else if (under?.type === "spare") {
        const spare = this.layout.spots.spare!;
        markAt = place(spare[0], spare[1], 0.07);
        markSize = 1.9;
      }
    } else this.over = null;
    canvas.style.cursor = held ? "grabbing" : this.over?.type === "cart" || this.over?.type === "person" ? "grab" : this.over?.type === "spare" ? "pointer" : "";

    if (this.mark) {
      const material = this.mark.material as THREE.MeshBasicMaterial;
      this.markShown = damp(this.markShown, markAt ? 1 : 0, 10, dt);
      if (markAt) {
        this.mark.position.copy(markAt);
        material.color.lerp(new THREE.Color(markColor), 1 - Math.exp(-12 * dt));
        const size = this.mark.scale.x;
        this.mark.scale.setScalar(this.markShown < 0.05 ? markSize : damp(size, markSize, 12, dt));
      }
      material.opacity = this.markShown * (held ? 0.9 : 0.5) * (0.82 + 0.18 * Math.sin(this.clock * 4));
      this.mark.visible = this.markShown > 0.01;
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

  /** Sets what stands in the stock bays, or null to clear them and their paint. */
  setStock(stock: BayStock[] | null) {
    this.stockNow = new Map((stock ?? []).map((entry) => [entry.itemId, entry]));
  }

  /** Lights one bay, as the pointer does: the page calls it for the row the pointer is on. */
  setHot(itemId: string | null) {
    this.hot = itemId;
  }

  /** Paints a bay on the floor: an outline round it and a place for its quantity in front. */
  private paintBay(bay: Bay): Pad {
    const [x0, y0, x1, y1] = bay.area;
    const wide = x1 - x0;
    const deep = y1 - y0;
    const flat = (width: number, depth: number, x: number, y: number, height: number, material: THREE.Material) => {
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, depth), material);
      mesh.rotation.x = -Math.PI / 2;
      mesh.position.copy(place(x, y, height));
      mesh.renderOrder = 2;
      this.scene.add(mesh);
      return mesh;
    };
    const paint = (map: THREE.Texture | null) =>
      new THREE.MeshBasicMaterial({ map, color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, toneMapped: false });

    // The outline is drawn at the bay's own shape, so its line is the same width on every bay.
    const scale = 128;
    const line = document.createElement("canvas");
    line.width = Math.round(wide * scale);
    line.height = Math.round(deep * scale);
    const pen = line.getContext("2d")!;
    pen.strokeStyle = "#fff";
    pen.lineWidth = 0.07 * scale;
    const inset = pen.lineWidth / 2 + 1;
    pen.strokeRect(inset, inset, line.width - inset * 2, line.height - inset * 2);
    // Paint on a worked floor is scuffed: short gaps break the line.
    pen.globalCompositeOperation = "destination-out";
    for (let i = 0; i < 26; i++) {
      const along = ((i * 0.6180339 + bay.slots.length * 0.37) % 1) * 2 * (line.width + line.height);
      const onTop = along < line.width * 2;
      const at = onTop ? along % line.width : (along - line.width * 2) % line.height;
      const far = onTop ? (along < line.width ? 0 : line.height - pen.lineWidth - 2) : along - line.width * 2 < line.height ? 0 : line.width - pen.lineWidth - 2;
      pen.globalAlpha = 0.25 + ((i * 7) % 5) * 0.12;
      if (onTop) pen.fillRect(at, far, 6 + (i % 4) * 5, pen.lineWidth + 2);
      else pen.fillRect(far, at, pen.lineWidth + 2, 6 + (i % 4) * 5);
    }
    const lineMap = new THREE.CanvasTexture(line);
    lineMap.colorSpace = THREE.SRGBColorSpace;
    lineMap.anisotropy = 8;

    const [lx, ly, lw] = bay.label;
    const text = document.createElement("canvas");
    text.width = Math.round(lw * 256);
    text.height = Math.round(LABEL_DEPTH * 256);
    const textMap = new THREE.CanvasTexture(text);
    textMap.colorSpace = THREE.SRGBColorSpace;
    textMap.anisotropy = 8;

    const cx = (x0 + x1) / 2;
    const cy = (y0 + y1) / 2;
    // The pointer finds a bay by an unseen box over it, tall enough to cover what stands there.
    const hit = new THREE.Mesh(new THREE.BoxGeometry(wide, 1.3, deep + LABEL_DEPTH));
    hit.position.copy(place(cx, cy - LABEL_DEPTH / 2, 0.65));
    hit.updateMatrixWorld();
    return {
      itemId: bay.itemId,
      outline: flat(wide, deep, cx, cy, 0.012, paint(lineMap)),
      fill: flat(wide - 0.1, deep - 0.1, cx, cy, 0.011, paint(null)),
      label: flat(lw, LABEL_DEPTH, lx, ly, 0.012, paint(textMap)),
      text,
      wrote: "",
      hit,
      shown: 0,
      glow: 0,
      tint: new THREE.Color(PAINT.ok)
    };
  }

  /** Stencils a bay's quantity onto its patch of floor. */
  private stencil(pad: Pad, quantity: number, tone: BayStock["tone"]) {
    const figures = String(Math.round(quantity));
    const wrote = `${figures}:${tone}`;
    if (pad.wrote === wrote) return;
    pad.wrote = wrote;
    const pen = pad.text.getContext("2d")!;
    const { width, height } = pad.text;
    pen.clearRect(0, 0, width, height);
    pen.textAlign = "center";
    pen.textBaseline = "middle";
    pen.font = `800 ${Math.round(height * 0.86)}px "Helvetica Neue", Arial, sans-serif`;
    // A dark plate behind the figures, as wide as they are: they read on any floor.
    const plate = Math.min(width - 4, pen.measureText(figures).width + height * 0.7);
    pen.fillStyle = "rgba(22, 24, 29, 0.86)";
    pen.beginPath();
    pen.roundRect((width - plate) / 2, 2, plate, height - 4, height * 0.16);
    pen.fill();
    pen.fillStyle = `#${new THREE.Color(PAINT[tone]).getHexString()}`;
    pen.fillText(figures, width / 2, height * 0.55);
    (pad.label.material as THREE.MeshBasicMaterial).map!.needsUpdate = true;
  }

  /** Which bay the pointer is over, if the bays are out and nothing is in the way of the camera. */
  private pick(): string | null {
    if (!this.pointer || this.stockNow.size === 0) return null;
    const ray = new THREE.Raycaster();
    ray.setFromCamera(
      new THREE.Vector2((this.pointer.x / this.host.clientWidth) * 2 - 1, -(this.pointer.y / this.host.clientHeight) * 2 + 1),
      this.camera
    );
    const hits = ray.intersectObjects(
      this.pads.map((pad) => pad.hit),
      false
    );
    return this.pads.find((pad) => pad.hit === hits[0]?.object)?.itemId ?? null;
  }

  private drawStock(dt: number) {
    for (const unit of this.stock) {
      const bay = BAYS.find((entry) => entry.itemId === unit.itemId)!;
      const want = unit.index < shownIn(bay, this.stockNow.get(unit.itemId)?.onHand ?? 0) ? 1 : 0;
      if (unit.shown !== want) {
        unit.shown = Math.abs(unit.shown - want) < 0.004 ? want : damp(unit.shown, want, 7, dt);
        unit.node.visible = unit.shown > 0;
        unit.node.scale.setScalar(Math.max(0.001, unit.shown));
      }
      // What stands in the bay that is pointed at lifts off the floor a little.
      unit.node.position.y = 0.16 * (this.pads.find((pad) => pad.itemId === unit.itemId)?.glow ?? 0);
    }

    const over = this.pick();
    if (over !== this.hovered) {
      this.hovered = over;
      this.renderer.domElement.style.cursor = over ? "pointer" : "";
      this.onBay?.(over);
    }
    const lit = this.hovered ?? this.hot;
    for (const pad of this.pads) {
      const stock = this.stockNow.get(pad.itemId);
      if (stock) this.stencil(pad, stock.onHand, stock.tone);
      pad.shown = damp(pad.shown, stock ? 1 : 0, 6, dt);
      pad.glow = damp(pad.glow, stock && lit === pad.itemId ? 1 : 0, 10, dt);
      pad.tint.lerp(new THREE.Color(PAINT[stock?.tone ?? "ok"]), 1 - Math.exp(-6 * dt));
      const set = (mesh: THREE.Mesh, opacity: number) => {
        const material = mesh.material as THREE.MeshBasicMaterial;
        material.opacity = opacity;
        material.color.copy(pad.tint);
        mesh.visible = opacity > 0.003;
      };
      set(pad.outline, pad.shown * (0.82 + 0.18 * pad.glow));
      // The plate carries its own colours.
      (pad.label.material as THREE.MeshBasicMaterial).opacity = pad.shown;
      pad.label.visible = pad.shown > 0.003;
      set(pad.fill, pad.shown * (0.05 + 0.5 * pad.glow));
      pad.label.scale.setScalar(1 + 0.35 * pad.glow);
    }
  }

  /** Glides the camera to look at one station or spot. */
  focus(stationId: string) {
    const at = this.spotOf(stationId);
    if (!at) return;
    const target = place(at[0], at[1], 1);
    this.flight = { target, position: target.clone().add(new THREE.Vector3(7.5, 7, 9.5)) };
  }

  /** Where a station or a named spot is, in floor metres. */
  private spotOf(where: string): [number, number] | null {
    return this.layout.stations[where]?.at ?? this.layout.spots[where] ?? null;
  }

  /** Where a station or spot is on the page, in pixels from the floor's corner. Null when it is out of view. */
  /** The station drawn at a point of the picture, in the picture's own pixels: the nearest one within reach, as the pointer finds it. */
  stationAt(x: number, y: number): string | null {
    const ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2((x / this.host.clientWidth) * 2 - 1, -(y / this.host.clientHeight) * 2 + 1), this.camera);
    const floor = this.ground(ray.ray);
    if (!floor) return null;
    let near: { place: string; far: number } | null = null;
    for (const [id, spot] of Object.entries(this.layout.stations)) {
      const far = Math.hypot(floor.x - spot.at[0], -floor.z - spot.at[1]);
      if (far < STATION_REACH && (!near || far < near.far)) near = { place: id, far };
    }
    return (near as { place: string } | null)?.place ?? null;
  }

  screenOf(where: string): { x: number; y: number } | null {
    const at = this.spotOf(where);
    if (!at) return null;
    const point = this.project(place(at[0], at[1], 0.8));
    return point.shown ? { x: point.x, y: point.y } : null;
  }

  /** Sends rings out across the floor from a station or spot, to show that something happened there. */
  ping(where: string, tone: "good" | "bad" | "plain" = "plain") {
    const at = this.spotOf(where);
    if (!at) return;
    const color = tone === "good" ? 0x4ade80 : tone === "bad" ? 0xff6b5e : 0xffb648;
    for (let i = 0; i < 3; i++) {
      const mesh = new THREE.Mesh(
        this.ringShape,
        new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false })
      );
      mesh.rotation.x = -Math.PI / 2;
      mesh.position.copy(place(at[0], at[1], 0.06 + i * 0.01));
      mesh.renderOrder = 5;
      this.scene.add(mesh);
      this.rings.push({ mesh, age: -i * 0.28 });
    }
  }

  private drawRings(dt: number) {
    this.rings = this.rings.filter((ring) => {
      ring.age += dt;
      const k = ring.age / 1.5;
      const material = ring.mesh.material as THREE.MeshBasicMaterial;
      if (k >= 1) {
        this.scene.remove(ring.mesh);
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

  /**
   * Draws one frame.
   * @param snap - true when the picture jumped (a seek), so nothing should glide to its new place.
   */
  draw(frame: Frame, dt: number, snap = false) {
    this.clock += dt;
    this.keepPace(dt);
    this.fly(dt);
    // From far out a low camera would sit inside the trees, so it stays higher the further it is.
    const out = THREE.MathUtils.clamp((this.camera.position.distanceTo(this.controls.target) - 22) / 38, 0, 1);
    this.controls.maxPolarAngle = 1.44 - 0.42 * out;
    this.controls.update();
    // Keep the floor in reach however far the camera is dragged.
    this.controls.target.x = THREE.MathUtils.clamp(this.controls.target.x, -16, 16);
    this.controls.target.z = THREE.MathUtils.clamp(this.controls.target.z, -12, 12);
    this.controls.target.y = THREE.MathUtils.clamp(this.controls.target.y, 0, 6);

    this.light(frame, dt, snap);
    this.drawStations(frame, dt);
    this.drawFigures(frame, dt, snap);
    this.drive(frame, dt, snap);
    this.drawMovers(frame, dt, snap);
    this.drawStock(dt);
    this.drawWalls(frame, dt);
    this.drawRings(dt);
    this.drawHands(dt);
    this.composer.render(dt);
    this.drawOverlay();
  }

  private fly(dt: number) {
    if (!this.flight) return;
    const k = 1 - Math.exp(-2.6 * dt);
    this.camera.position.lerp(this.flight.position, k);
    this.controls.target.lerp(this.flight.target, k);
    if (this.camera.position.distanceTo(this.flight.position) < 0.02) this.flight = null;
  }

  private light(frame: Frame, dt: number, snap: boolean) {
    this.night = snap ? frame.night : damp(this.night, frame.night, 3, dt);
    const n = this.night;
    // The sun rises on one side of the yard and sets on the other, so shadows turn through the day.
    const arc = THREE.MathUtils.clamp((frame.hour - 5) / 14, 0, 1) * Math.PI;
    const sunGoal = new THREE.Vector3(Math.cos(arc) * 30, 5 + Math.sin(arc) * 27, 11).lerp(MOON, n);
    if (snap) this.sunAt.copy(sunGoal);
    else this.sunAt.lerp(sunGoal, 1 - Math.exp(-1.6 * dt));
    this.sun.position.copy(this.sunAt);
    const dusk = Math.max(0, 1 - Math.min(Math.abs(frame.hour - 18.6), Math.abs(frame.hour - 6.4)) / 1.9) * (1 - n * 0.6);
    const low = SKY_DAY.low.clone().lerp(SKY_NIGHT.low, n).lerp(SKY_DUSK, dusk * 0.7);
    if (this.dome) {
      (this.dome.uniforms.top!.value as THREE.Color).copy(SKY_DAY.top).lerp(SKY_NIGHT.top, n);
      (this.dome.uniforms.low!.value as THREE.Color).copy(low);
    }
    if (this.stars) this.stars.opacity = Math.max(0, n * 1.4 - 0.4);
    this.cloudColor.color.setRGB(1, 1, 1).lerp(SKY_NIGHT.low, n * 0.85).lerp(SKY_DUSK, dusk * 0.35);
    this.clouds.rotation.y += dt * 0.006;
    const sky = (this.scene.background as THREE.Color).copy(low);
    (this.scene.fog as THREE.Fog).color.copy(sky);
    this.sun.color.copy(DAY.sun).lerp(NIGHT.sun, n);
    this.sun.intensity = 3.6 - 3.25 * n;
    this.sky.color.copy(sky);
    this.sky.groundColor.copy(DAY.ground).lerp(NIGHT.ground, n);
    this.sky.intensity = 0.42 - 0.24 * n;
    this.scene.environmentIntensity = 0.38 - 0.26 * n;
    if (this.lampGlow) this.lampGlow.emissiveIntensity = 5 * n;
    for (const glow of this.landGlow) glow.emissiveIntensity = 4 * n;
    // By day the lamps are off, and are not drawn: their beams are hidden with the roof.
    // Nights pass in a moment when the clock runs fast, so the lamps go out quicker than the sky brightens.
    this.lampsOn = snap ? frame.night : damp(this.lampsOn, frame.night, 14, dt);
    if (this.poolGlow) {
      this.poolGlow.opacity = 0.2 * Math.min(n, this.lampsOn);
      this.poolGlow.visible = this.poolGlow.opacity > 0.004;
    }
    for (const light of this.lampLights) light.intensity = 24 * n;
  }

  /** The spot a person stands on at a station: its marked ones first, then further along the same side. */
  private standAt(id: string, slot: number): { at: THREE.Vector3; facing: number } | null {
    const spot = this.layout.stations[id];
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
  private drawFigures(frame: Frame, dt: number, snap: boolean) {
    if (this.people.length === 0) return;
    const want = new Map<string, { place: string; slot: number }>();
    for (const [id, station] of Object.entries(this.stations)) {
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
      this.scene.add(node);
      this.figures.set(name, { name, node, shown: 0, place: null, slot: 0 });
    }
    this.walking = false;
    let index = 0;
    for (const figure of this.figures.values()) {
      index++;
      const to = want.get(figure.name) ?? null;
      const carried = this.held?.node === figure.node;
      const stand = to ? this.standAt(to.place, to.slot) : null;
      figure.place = to?.place ?? null;
      if (to) figure.slot = to.slot;
      const goal = carried || stand ? 1 : 0;
      figure.shown = snap ? goal : damp(figure.shown, goal, 6, dt);
      if (Math.abs(figure.shown - goal) > 0.01) this.walking = true;
      const node = figure.node;
      node.visible = figure.shown > 0.01;
      node.scale.setScalar(Math.max(0.001, figure.shown));
      if (carried || !stand) continue;
      const gap = Math.hypot(stand.at.x - node.position.x, stand.at.z - node.position.z);
      if (snap || figure.shown < 0.05 || gap < 0.02) {
        // Coming in, or already there: stand on the spot, facing the machine.
        if (snap || figure.shown < 0.05) {
          node.position.copy(stand.at);
          node.rotation.set(0, stand.facing, 0);
        } else {
          node.rotation.y = dampAngle(node.rotation.y, stand.facing, 8, dt);
          node.rotation.z = damp(node.rotation.z, 0, 10, dt);
          node.position.y = Math.abs(Math.sin(this.clock * 2.2 + index * 1.7)) * 0.02;
        }
        continue;
      }
      // Walking: a steady pace that eases off over the last steps, turned the way they go.
      this.walking = true;
      const step = Math.min(gap, Math.min(WALK_PACE, 0.6 + gap * 4) * dt);
      node.position.x += ((stand.at.x - node.position.x) / gap) * step;
      node.position.z += ((stand.at.z - node.position.z) / gap) * step;
      node.position.y = damp(node.position.y, 0, 9, dt) + Math.abs(Math.sin(this.clock * 9)) * 0.03 * Math.min(1, gap);
      node.rotation.z = damp(node.rotation.z, 0, 10, dt);
      const heading = gap > 0.5 ? Math.atan2(-(stand.at.z - node.position.z), stand.at.x - node.position.x) : stand.facing;
      node.rotation.y = dampAngle(node.rotation.y, heading, 8, dt);
    }
  }

  private drawStations(frame: Frame, dt: number) {
    // A second machine eases onto its bay, and eases away when it is sent back.
    if (this.second) {
      this.second.grown = damp(this.second.grown, 1, 5, dt);
      this.second.wrap.scale.setScalar(Math.max(0.001, this.second.grown));
    }
    this.leaving = this.leaving.filter((gone) => {
      gone.grown = damp(gone.grown, 0, 7, dt);
      gone.wrap.scale.setScalar(Math.max(0.001, gone.grown));
      if (gone.grown > 0.01) return true;
      this.scene.remove(gone.wrap);
      return false;
    });
    let arc = 0;
    for (const [id, station] of Object.entries(this.stations)) {
      const state = frame.stations[id] ?? "idle";
      if (state !== station.state) {
        station.variants[station.state].visible = false;
        station.variants[state].visible = true;
        station.state = state;
      }
      // Machines wind up and down; they do not start at full speed.
      station.speed = damp(station.speed, state === "running" ? 1 : 0, 2.2, dt);
      station.heat = damp(station.heat, state === "running" ? 1 : 0, 4, dt);
      station.smoke = damp(station.smoke, state === "down" ? 1 : 0, 2, dt);
      station.angle += station.speed * dt * 14;
      for (const spinner of station.spinners) spinner.node.rotation[spinner.axis] = station.angle;
      if (id === "welder" && station.heat > 0.02) {
        this.arc.position.copy(station.work).add(new THREE.Vector3(-0.15, 0.35, 0));
        arc = station.heat * (7 + 12 * Math.abs(Math.sin(this.clock * 47) * Math.sin(this.clock * 13.3)));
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

  /**
   * The forklift goes where the frame puts it, and turns to face the way it is
   * driving. The frame moves it only to fetch a load and put it away, so it
   * stands still whenever the clock does.
   */
  private drive(frame: Frame, dt: number, snap: boolean) {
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

  private drawMovers(frame: Frame, dt: number, snap: boolean) {
    const seen = new Set<string>();
    for (const actor of frame.actors) {
      const template = this.props[actor.prop];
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
      const inHand = this.held?.what.type === "cart" && actor.key === `job:${this.held.what.jobId}`;
      if (inHand) goal.set(this.held!.at.x, 0, this.held!.at.z);
      if (fork) {
        const facing = fork.node.rotation.y;
        goal.set(fork.node.position.x + Math.cos(facing) * FORK_REACH, 0, fork.node.position.z - Math.sin(facing) * FORK_REACH);
      }
      let mover = this.movers.get(actor.key);
      if (!mover) {
        const node = template.clone(true);
        node.position.copy(goal);
        node.scale.setScalar(0.001);
        node.rotation.y = actor.heading ?? rest ?? 0;
        this.scene.add(node);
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
        mover.hop = { from: mover.node.position.clone(), done: 0, seconds: Math.min(1.8, Math.max(0.7, Math.hypot(goal.x - mover.node.position.x, goal.z - mover.node.position.z) / HOP_PACE)) };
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
      mover.node.position.y = fork ? FORK_REST + FORK_LIFT * fork.lift : snap ? 0 : damp(mover.node.position.y, inHand ? 0.32 : 0, 8, dt);
      if (mover.pusher) {
        // Someone walks the cart to where it is going, and steps away once it is there. Nobody walks a load the forklift has.
        const away = !fork && !inHand && mover.node.position.distanceTo(goal) > 0.12;
        mover.moving = damp(mover.moving, away ? 1 : 0, 6, dt);
        mover.pusher.scale.setScalar(Math.max(0.001, mover.moving));
        mover.pusher.position.y = Math.abs(Math.sin(this.clock * 9)) * 0.045 * mover.moving;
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
        this.scene.remove(mover.node);
        this.movers.delete(key);
      }
    }
  }

  /** Which way along x leads away from the nearest station: -1 or 1. */
  private awayFromStation(x: number, y: number): number {
    let nearest = Infinity;
    let side = 1;
    for (const spot of Object.values(this.layout.stations)) {
      const distance = Math.hypot(spot.at[0] - x, spot.at[1] - y);
      if (distance < nearest) {
        nearest = distance;
        side = x < spot.at[0] ? -1 : 1;
      }
    }
    return side;
  }

  private drawWalls(frame: Frame, dt: number) {
    for (const wall of this.walls) {
      // A wall between the camera and the floor drops out of the way.
      const outside = this.camera.position.clone().sub(wall.at).dot(wall.normal) > -1.5;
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

  private project(at: THREE.Vector3): { x: number; y: number; shown: boolean } {
    const point = at.clone().project(this.camera);
    return {
      x: (point.x * 0.5 + 0.5) * this.host.clientWidth,
      y: (-point.y * 0.5 + 0.5) * this.host.clientHeight,
      shown: point.z < 1 && Math.abs(point.x) < 1.3 && Math.abs(point.y) < 1.3
    };
  }

  /** Pins the page's labels to their places in the scene. */
  private drawOverlay() {
    for (const element of this.overlay.querySelectorAll<HTMLElement>("[data-anchor]")) {
      const spot = this.spotOf(element.dataset.anchor ?? "");
      if (!spot) continue;
      const at = this.project(place(spot[0], spot[1], WALL_HEIGHT - 0.6));
      element.style.transform = `translate3d(${at.x.toFixed(1)}px, ${at.y.toFixed(1)}px, 0) translate(-50%, -100%)`;
      element.style.visibility = at.shown ? "visible" : "hidden";
    }
  }

  dispose() {
    this.disposed = true;
    this.observer.disconnect();
    this.controls.dispose();
    this.scene.traverse((node) => {
      const mesh = node as THREE.Mesh;
      if (!mesh.isMesh && !(node as THREE.Points).isPoints) return;
      mesh.geometry.dispose();
      for (const material of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) material.dispose();
    });
    this.dot.dispose();
    this.ringShape.dispose();
    this.composer.dispose();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }
}
