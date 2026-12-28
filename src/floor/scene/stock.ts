// SPDX-License-Identifier: AGPL-3.0-only
// The stock bays in the warehouse corner: what stands in each, its floor paint and its quantity.
import * as THREE from "three";
import { BAYS, type Bay, type BayStock, LABEL_DEPTH, shownIn } from "../bays.ts";
import { damp, place } from "./maths.ts";
import type { Stage } from "./stage.ts";
import type { Pad } from "./types.ts";

/** Floor paint by what a bay needs: safety yellow, then orange and red as on the page. */
const PAINT = { ok: 0xf2c230, wanted: 0xff8a3d, short: 0xff5a4d } as const;

export class StockBays {
  /** The models standing in the stock bays, and how far each has grown in. */
  stock: { itemId: string; index: number; node: THREE.Object3D; shown: number }[] = [];
  stockNow = new Map<string, BayStock>();
  /** The paint of each bay: its outline, the tint that fills it when pointed at, and its quantity. */
  pads: Pad[] = [];
  hovered: string | null = null;
  hot: string | null = null;
  /** Told which bay the pointer is over, and which one was clicked. */
  onBay: ((itemId: string | null) => void) | null = null;
  onBayClick: ((itemId: string) => void) | null = null;

  constructor(private stage: Stage) {}

  /** Stands a model on every place stock can be, and paints each bay. */
  build() {
    // Every place stock can stand gets its model once; a bay then grows and empties by showing them.
    for (const bay of BAYS) {
      const model = this.stage.props[bay.itemId];
      if (!model) continue;
      bay.slots.forEach(([x, y, facing], index) => {
        const node = model.clone(true);
        node.position.copy(place(x, y));
        node.rotation.y = facing;
        node.scale.setScalar(0.001);
        node.visible = false;
        this.stage.scene.add(node);
        this.stock.push({ itemId: bay.itemId, index, node, shown: 0 });
      });
      this.pads.push(this.paintBay(bay));
    }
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
      this.stage.scene.add(mesh);
      return mesh;
    };
    const paint = (map: THREE.Texture | null) =>
      new THREE.MeshBasicMaterial({
        map,
        color: 0xffffff,
        transparent: true,
        opacity: 0,
        depthWrite: false,
        toneMapped: false
      });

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
      const far = onTop
        ? along < line.width
          ? 0
          : line.height - pen.lineWidth - 2
        : along - line.width * 2 < line.height
          ? 0
          : line.width - pen.lineWidth - 2;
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
    if (!this.stage.pointer || this.stockNow.size === 0) return null;
    const ray = new THREE.Raycaster();
    ray.setFromCamera(
      new THREE.Vector2(
        (this.stage.pointer.x / this.stage.host.clientWidth) * 2 - 1,
        -(this.stage.pointer.y / this.stage.host.clientHeight) * 2 + 1
      ),
      this.stage.camera
    );
    const hits = ray.intersectObjects(
      this.pads.map((pad) => pad.hit),
      false
    );
    return this.pads.find((pad) => pad.hit === hits[0]?.object)?.itemId ?? null;
  }

  draw(dt: number) {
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
      this.stage.renderer.domElement.style.cursor = over ? "pointer" : "";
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
}
