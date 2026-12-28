// SPDX-License-Identifier: AGPL-3.0-only
// Where stock stands in the warehouse corner of the floor, in floor metres.
// The scene stands the models there, paints each bay's outline on the floor
// and paints the quantity in front of it.

export type Bay = {
  itemId: string;
  /** Where each unit stands: x, y and the way it faces. A bay shows at most this many. */
  slots: [number, number, number][];
  /** The painted outline of the bay: x from, y from, x to, y to. */
  area: [number, number, number, number];
  /** Where the quantity is painted, on the side the camera stands: centre x, centre y, width. */
  label: [number, number, number];
};

/** How deep the painted quantity is, front to back. */
export const LABEL_DEPTH = 0.5;

const QUARTER = Math.PI / 2;
/** A part stands on one cart, whatever the quantity: the painted number carries it. */
const cart = (itemId: string, x: number): Bay => ({
  itemId,
  slots: [[x, 6.85, QUARTER]],
  area: [x - 0.5, 6.05, x + 0.5, 7.65],
  label: [x, 5.75, 1]
});
/** Finished bikes stand side by side, one model for each bike up to the bay's width. */
const row = (
  itemId: string,
  from: number,
  count: number,
  y: number,
  pitch: number,
  long: number,
  labelY: number,
  /** The way the bikes face, and how far their middle is from the point they stand on, towards the back wall. */
  facing = QUARTER,
  shift = 0
): Bay => {
  const to = from + (count - 1) * pitch;
  return {
    itemId,
    slots: Array.from({ length: count }, (_, i) => [from + i * pitch, y, facing] as [number, number, number]),
    area: [from - 0.4, y + shift - long / 2 - 0.08, to + 0.4, y + shift + long / 2 + 0.08],
    label: [(from + to) / 2, labelY, 1.6]
  };
};

export const BAYS: Bay[] = [
  row("city-bike", -11.0, 5, 4.25, 0.68, 1.8, 2.99),
  // In line with the city bikes: clear of the saw's way in, and of the spot where the forklift sets loads down.
  // The long bikes stand nose out, so their tails stop short of the part carts behind them.
  row("cargo-bike", -7.45, 3, 4.25, 0.7, 2.58, 2.2, -QUARTER, -0.4),
  cart("frame", -10.75),
  cart("cargo-box", -9.65),
  cart("wheel", -8.55),
  cart("tube", -7.45),
  cart("sheet", -6.35)
];

/** How many models a bay shows for a quantity: every unit, up to its slots. */
export const shownIn = (bay: Bay, quantity: number) => Math.max(0, Math.min(bay.slots.length, Math.floor(quantity)));

/** What the scene needs to know about one bay's stock. */
export type BayStock = {
  itemId: string;
  onHand: number;
  /** Covered, asked for by MRP, or short of what is promised: it colours the bay's paint. */
  tone: "ok" | "wanted" | "short";
};
